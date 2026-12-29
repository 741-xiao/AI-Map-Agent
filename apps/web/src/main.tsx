import { useEffect, useMemo, useRef, useState } from 'react'
import type { CSSProperties } from 'react'
import { createRoot } from 'react-dom/client'
import type { GeoJSONSource, Map as MapLibreMap, Marker as MapLibreMarker } from 'maplibre-gl'
import { Bot, LocateFixed, MapPinned, Navigation, Palette, Search, Send, Settings2, Star, X } from 'lucide-react'
import 'maplibre-gl/dist/maplibre-gl.css'
import './styles.css'

type Coordinates = { longitude: number; latitude: number }
type Place = Coordinates & { id: string; name: string; category?: string; address?: string; distance_meters?: number; rating?: number; price?: number; rating_known?: boolean; price_known?: boolean }
type Route = { mode: string; distance_meters?: number; duration_seconds?: number; polyline?: Coordinates[] }
type Result = { ready: boolean; summary: string; markers: Place[]; warnings: string[]; route?: Route }
type ChatResponse = { ready: boolean; message: string; provider: string }
type Settings = { accent: string; radius: number; mode: string; apiBase: string }

const DEFAULT_QUERY = '查找我附近3公里内评分高、价格适中的餐厅，并规划步行路线'
const DEFAULT_API_BASE = 'https://ai-map-agent.onrender.com'
const DEFAULT_SETTINGS: Settings = { accent: '#2563eb', radius: 3000, mode: 'driving', apiBase: import.meta.env.VITE_API_BASE_URL || DEFAULT_API_BASE }
const DEFAULT_CENTER: [number, number] = [116.397, 39.908]
const sessionId = (() => {
  const key = 'ai-map-agent-session'
  const saved = localStorage.getItem(key)
  if (saved) return saved
  const id = crypto.randomUUID()
  localStorage.setItem(key, id)
  return id
})()

function loadSettings(): Settings {
  try {
    const saved = JSON.parse(localStorage.getItem('ai-map-agent-settings') || '{}') as Partial<Settings>
    const legacy = new Set(['http://localhost:8000', 'http://127.0.0.1:8000', 'http://10.0.2.2:8000'])
    const apiBase = !saved.apiBase || legacy.has(saved.apiBase.replace(/\/$/, '')) ? DEFAULT_SETTINGS.apiBase : saved.apiBase
    return { ...DEFAULT_SETTINGS, ...saved, apiBase }
  } catch { return DEFAULT_SETTINGS }
}

function escapeHtml(value: string): string { return value.replace(/[&<>'"]/g, char => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', "'": '&#39;', '"': '&quot;' }[char] || char)) }

function MapCanvas({ position, places, route, dark, selectedId, onSelect }: { position: Coordinates | null; places: Place[]; route?: Route; dark: boolean; selectedId?: string; onSelect: (place: Place) => void }) {
  const container = useRef<HTMLDivElement>(null)
  const map = useRef<MapLibreMap | null>(null)
  const markers = useRef<MapLibreMarker[]>([])
  const [library, setLibrary] = useState<typeof import('maplibre-gl') | null>(null)
  const center = position ? [position.longitude, position.latitude] as [number, number] : DEFAULT_CENTER

  useEffect(() => {
    let cancelled = false
    import('maplibre-gl').then(module => { if (!cancelled) setLibrary(module) })
    return () => { cancelled = true }
  }, [])

  useEffect(() => {
    if (!container.current || map.current || !library) return
    map.current = new library.Map({
      container: container.current,
      center,
      zoom: position ? 13 : 11,
      style: { version: 8, sources: { osm: { type: 'raster', tiles: ['https://a.basemaps.cartocdn.com/light_all/{z}/{x}/{y}.png'], tileSize: 256, attribution: '© OpenStreetMap contributors © CARTO' } }, layers: [{ id: 'background', type: 'background', paint: { 'background-color': '#dbeafe' } }, { id: 'osm', type: 'raster', source: 'osm' }] },
    })
    map.current.addControl(new library.NavigationControl({ showCompass: false }), 'bottom-right')
    return () => { map.current?.remove(); map.current = null }
  }, [library])

  useEffect(() => {
    const currentMap = map.current
    if (!currentMap) return
    currentMap.jumpTo({ center, zoom: position ? 13 : currentMap.getZoom() })
    markers.current.forEach(marker => marker.remove())
    markers.current = []
    if (!library) return
    if (position) markers.current.push(new library.Marker({ color: '#0ea5e9' }).setLngLat([position.longitude, position.latitude]).setPopup(new library.Popup().setText('当前位置')).addTo(currentMap))
    places.forEach((place, index) => {
      const marker = new library.Marker({ color: place.id === selectedId ? '#2563eb' : '#ef4444' }).setLngLat([place.longitude, place.latitude]).setPopup(new library.Popup({ offset: 22 }).setHTML(`<strong>${escapeHtml(place.name)}</strong><br>${escapeHtml(place.address || '地址未知')}`))
      marker.getElement().setAttribute('aria-label', place.name)
      marker.getElement().addEventListener('click', () => onSelect(place))
      marker.addTo(currentMap)
      markers.current.push(marker)
      if (index === 0 && !position) currentMap.flyTo({ center: [place.longitude, place.latitude], zoom: 14 })
    })
    const routeCoordinates = route?.polyline?.map(point => [point.longitude, point.latitude]) || []
    const drawRoute = () => {
      const source = currentMap.getSource('agent-route') as GeoJSONSource | undefined
      const geometry = { type: 'LineString' as const, coordinates: routeCoordinates }
      if (source) source.setData({ type: 'Feature', properties: {}, geometry })
      else currentMap.addSource('agent-route', { type: 'geojson', data: { type: 'Feature', properties: {}, geometry } })
      if (!currentMap.getLayer('agent-route-line')) currentMap.addLayer({ id: 'agent-route-line', type: 'line', source: 'agent-route', paint: { 'line-color': '#2563eb', 'line-width': 5, 'line-opacity': 0.85 } })
    }
    if (routeCoordinates.length > 1) currentMap.isStyleLoaded() ? drawRoute() : currentMap.once('load', drawRoute)
    else if (currentMap.getLayer('agent-route-line')) currentMap.removeLayer('agent-route-line')
  }, [library, position, places, route, selectedId, onSelect])

  return <div className={`map-canvas ${dark ? 'map-dark' : ''}`} ref={container}><div className="map-overlay"><MapPinned size={15} /> MapLibre live map</div></div>
}

function App() {
  const [query, setQuery] = useState(DEFAULT_QUERY)
  const [position, setPosition] = useState<Coordinates | null>(null)
  const [positionStatus, setPositionStatus] = useState('等待定位权限')
  const [result, setResult] = useState<Result | null>(null)
  const [selected, setSelected] = useState<Place | null>(null)
  const [busy, setBusy] = useState(false)
  const [dark, setDark] = useState(localStorage.getItem('ai-map-agent-theme') !== 'light')
  const [settingsOpen, setSettingsOpen] = useState(false)
  const [settings, setSettings] = useState(loadSettings)

  const locate = () => {
    if (!navigator.geolocation) { setPositionStatus('当前浏览器不支持定位'); return }
    setPositionStatus('正在获取当前位置…')
    navigator.geolocation.getCurrentPosition(
      value => { setPosition({ latitude: value.coords.latitude, longitude: value.coords.longitude }); setPositionStatus('已获取当前位置') },
      error => setPositionStatus(`定位失败：${error.message}`),
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 30000 },
    )
  }

  const execute = async () => {
    const mapIntent = /附近|餐厅|饭店|美食|路线|导航|地图|位置|公里|地点|搜索|restaurant|route|navigate|directions/i.test(query)
    setBusy(true)
    try {
      if (!mapIntent) {
        const response = await fetch(`${settings.apiBase.replace(/\/$/, '')}/api/v1/chat`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ query, user_id: sessionId }) })
        const data = await response.json() as ChatResponse
        if (!response.ok) throw new Error(data.message || `HTTP ${response.status}`)
        setResult({ ready: data.ready, summary: data.message, markers: [], warnings: [] })
        setSelected(null)
      } else {
        if (!position) { locate(); setPositionStatus('请允许定位后再次发送查询'); return }
        const modeHint = settings.mode === 'walking' ? '步行' : settings.mode === 'bicycling' ? '骑行' : settings.mode === 'transit' ? '公交' : '驾车'
        const response = await fetch(`${settings.apiBase.replace(/\/$/, '')}/api/v1/agent/execute`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ query: `${query}\n默认出行方式：${modeHint}`, ...position, radius_meters: settings.radius, user_id: sessionId }) })
        const data = await response.json() as Result
        if (!response.ok) throw new Error(data.summary || `HTTP ${response.status}`)
        setResult(data)
        setSelected(data.markers[0] || null)
      }
    } catch (error) { setResult({ ready: false, summary: `无法连接后端：${String(error)}`, markers: [], warnings: [] }) }
    finally { setBusy(false) }
  }

  const saveSettings = (next: Settings) => { setSettings(next); localStorage.setItem('ai-map-agent-settings', JSON.stringify(next)); setSettingsOpen(false) }
  const places = useMemo(() => result?.markers || [], [result])
  return <div className={`app ${dark ? 'dark' : ''}`} style={{ '--accent': settings.accent } as CSSProperties}>
    <header className="topbar"><div className="brand"><div className="brand-icon"><Bot size={20} /></div><div><strong>smooth map agent</strong><span>旅行规划 · 工具调用 · 长期记忆</span></div></div><div className="top-actions"><button className="icon-button" onClick={() => { setDark(!dark); localStorage.setItem('ai-map-agent-theme', dark ? 'light' : 'dark') }} title="切换主题"><Palette size={17} /></button><button className="icon-button" onClick={() => setSettingsOpen(true)} title="自定义界面"><Settings2 size={18} /></button></div></header>
    <main className="workspace"><section className="map-panel"><div className="map-toolbar"><div className="status-chip"><span className="pulse" />{positionStatus}</div><button className="secondary" onClick={locate}><LocateFixed size={16} />更新位置</button></div><MapCanvas position={position} places={places} route={result?.route} dark={dark} selectedId={selected?.id} onSelect={setSelected} />{selected && <div className="selected-card"><div><b>{selected.name}</b><small>{selected.address || '地址未知'}</small></div><button className="primary" onClick={() => window.open(`https://www.openstreetmap.org/?mlat=${selected.latitude}&mlon=${selected.longitude}#map=18/${selected.latitude}/${selected.longitude}`, '_blank', 'noopener,noreferrer')}><Navigation size={16} />导航</button></div>}</section>
      <aside className="side-panel"><div className="panel-heading"><div><span className="eyebrow">AGENT SESSION</span><h1>旅行助手</h1></div><span className="live-dot">LIVE</span></div><div className="query-box"><textarea aria-label="查询内容" value={query} onChange={event => setQuery(event.target.value)} /><button className="send" onClick={execute} disabled={busy}>{busy ? <span className="spinner" /> : <Send size={17} />}</button></div><div className="quick-actions"><button onClick={locate}><LocateFixed size={15} />我的位置</button><button onClick={() => setQuery(DEFAULT_QUERY)}><Search size={15} />示例查询</button></div>{result && <div className={`report ${result.ready ? '' : 'blocked'}`}><div className="report-title"><Bot size={17} /><b>{result.ready ? 'AI 规划完成' : '需要配置服务'}</b></div><p>{result.summary}</p>{result.route && <div className="route-summary"><Navigation size={15} /><span>{result.route.distance_meters ? `${(result.route.distance_meters / 1000).toFixed(1)} km` : '距离未知'} · {result.route.duration_seconds ? `${Math.round(result.route.duration_seconds / 60)} 分钟` : '时间未知'}</span></div>}{result.warnings.map(warning => <small key={warning}>· {warning}</small>)}</div>}<div className="places-header"><b>候选地点</b><span>{places.length} 个结果</span></div><div className="places-list">{places.map((place, index) => <button className={`place-card ${selected?.id === place.id ? 'active' : ''}`} key={place.id} onClick={() => setSelected(place)}><div className="rank">{index + 1}</div><div className="place-body"><strong>{place.name}</strong><small>{place.address || '地址未知'}</small><div className="place-meta"><span><Star size={13} fill="currentColor" />{place.rating_known && place.rating != null ? place.rating.toFixed(1) : '未知'}</span><span>{place.distance_meters != null ? `${place.distance_meters}m` : '距离未知'}</span><span>{place.price_known && place.price != null ? `¥${place.price.toFixed(0)}` : '价格未知'}</span></div></div></button>)}{!places.length && <div className="empty"><Search size={22} /><p>先获取位置，再输入查询<br />结果会同步显示在 MapLibre 地图上</p></div>}</div></aside></main>
    {settingsOpen && <SettingsPanel value={settings} onClose={() => setSettingsOpen(false)} onSave={saveSettings} />}
  </div>
}

function SettingsPanel({ value, onClose, onSave }: { value: Settings; onClose: () => void; onSave: (value: Settings) => void }) {
  const [draft, setDraft] = useState(value)
  return <div className="modal-backdrop" onClick={onClose}><section className="settings-panel" onClick={event => event.stopPropagation()}><div className="settings-heading"><div><span className="eyebrow">PERSONALIZE</span><h2>界面与服务</h2></div><button className="icon-button" onClick={onClose}><X size={17} /></button></div><label>强调色<input type="color" value={draft.accent} onChange={event => setDraft({ ...draft, accent: event.target.value })} /></label><label>搜索半径<select value={draft.radius} onChange={event => setDraft({ ...draft, radius: Number(event.target.value) })}><option value={1000}>1 公里</option><option value={3000}>3 公里</option><option value={5000}>5 公里</option><option value={10000}>10 公里</option></select></label><label>默认出行方式<select value={draft.mode} onChange={event => setDraft({ ...draft, mode: event.target.value })}><option value="driving">驾车</option><option value="walking">步行</option><option value="bicycling">骑行</option><option value="transit">公交</option></select></label><label>后端地址<input value={draft.apiBase} onChange={event => setDraft({ ...draft, apiBase: event.target.value })} placeholder="https://ai-map-agent.onrender.com" /></label><button className="primary save-settings" onClick={() => onSave(draft)}>保存设置</button></section></div>
}

createRoot(document.getElementById('root')!).render(<App />)
