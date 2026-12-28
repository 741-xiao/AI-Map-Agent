import React, { useMemo, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { Bot, LocateFixed, Navigation, Search, Send, Settings2, Star, Utensils } from 'lucide-react'
import './styles.css'

type Place = { id: string; name: string; address?: string; longitude?: number; latitude?: number; distance_meters?: number; rating?: number; price?: number; rating_known?: boolean; price_known?: boolean }
type Result = { ready: boolean; summary: string; markers: Place[]; warnings: string[]; route?: { mode: string; distance_meters?: number; duration_seconds?: number } }
const API = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'
const defaultQuery = '帮我查找附近3公里以内的饭店，优先推荐价格便宜、评价较好、距离较近的饭店，并规划前往路线。'

function App() {
  const [query, setQuery] = useState(defaultQuery)
  const [position, setPosition] = useState<{ latitude: number; longitude: number } | null>(null)
  const [positionStatus, setPositionStatus] = useState('等待定位授权')
  const [result, setResult] = useState<Result | null>(null)
  const [selected, setSelected] = useState<Place | null>(null)
  const [busy, setBusy] = useState(false)
  const [dark, setDark] = useState(true)

  const locate = () => {
    if (!navigator.geolocation) { setPositionStatus('浏览器不支持定位'); return }
    setPositionStatus('正在获取当前位置…')
    navigator.geolocation.getCurrentPosition(
      value => { setPosition({ latitude: value.coords.latitude, longitude: value.coords.longitude }); setPositionStatus('已获取当前位置') },
      error => setPositionStatus(`定位未授权：${error.message}`),
      { enableHighAccuracy: true, timeout: 10000 }
    )
  }

  const execute = async () => {
    if (!position) { locate(); setPositionStatus('请先允许定位，再发送查询'); return }
    setBusy(true)
    try {
      const response = await fetch(`${API}/api/v1/agent/execute`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ query, ...position }) })
      const data = await response.json() as Result
      setResult(data)
      setSelected(data.markers[0] || null)
    } catch (error) { setResult({ ready: false, summary: `无法连接后端：${String(error)}`, markers: [], warnings: [] }) }
    finally { setBusy(false) }
  }

  const mapPoints = useMemo(() => result?.markers || [], [result])
  return <div className={dark ? 'app dark' : 'app'}>
    <header className="topbar"><div className="brand"><div className="brand-icon"><Bot size={20} /></div><div><strong>AI Map Agent</strong><span>位置智能中枢</span></div></div><div className="top-actions"><button className="icon-button" onClick={() => setDark(!dark)} title="切换主题">{dark ? '☀' : '☾'}</button><button className="icon-button" title="配置"><Settings2 size={18} /></button></div></header>
    <main className="workspace">
      <section className="map-panel"><div className="map-toolbar"><div className="status-chip"><span className="pulse" />{positionStatus}</div><button className="secondary" onClick={locate}><LocateFixed size={16} />重新定位</button></div><div className="map-surface" onClick={() => setSelected(null)}><div className="map-grid" /><div className="map-label label-a">AI 位置视图</div><div className="map-label label-b">点击地图选择位置</div><div className="road road-a" /><div className="road road-b" /><div className="route-line" />{position && <div className="user-pin" style={{ left: '50%', top: '52%' }}><span /></div>}{mapPoints.map((place, index) => <button key={place.id} className={`map-pin ${selected?.id === place.id ? 'selected' : ''}`} style={{ left: `${35 + (index % 4) * 12}%`, top: `${35 + Math.floor(index / 4) * 13}%` }} onClick={event => { event.stopPropagation(); setSelected(place) }}><span>{index + 1}</span></button>)}</div>{selected && <div className="selected-card"><div><b>{selected.name}</b><small>{selected.address || '地址未知'}</small></div><button className="primary" onClick={() => alert('导航由设备系统接管，后端路线数据已准备。')}><Navigation size={16} />导航</button></div>}</section>
      <aside className="side-panel"><div className="panel-heading"><div><span className="eyebrow">AGENT SESSION</span><h1>附近饭店</h1></div><span className="live-dot">LIVE</span></div><div className="query-box"><textarea value={query} onChange={event => setQuery(event.target.value)} /><button className="send" onClick={execute} disabled={busy}>{busy ? <span className="spinner" /> : <Send size={17} />}</button></div><div className="quick-actions"><button onClick={locate}><LocateFixed size={15} />我的位置</button><button onClick={() => setQuery(defaultQuery)}><Utensils size={15} />便宜饭店</button></div>{result && <div className={`report ${result.ready ? '' : 'blocked'}`}><div className="report-title"><Bot size={17} /><b>{result.ready ? 'AI 分析完成' : '需要配置服务'}</b></div><p>{result.summary}</p>{result.route && <div className="route-summary"><Navigation size={15} /><span>{result.route.distance_meters ? `${(result.route.distance_meters / 1000).toFixed(1)} km` : '距离未知'} · {result.route.duration_seconds ? `${Math.round(result.route.duration_seconds / 60)} 分钟` : '时间未知'}</span></div>}{result.warnings.map(warning => <small key={warning}>ⓘ {warning}</small>)}</div>}<div className="places-header"><b>候选地点</b><span>{mapPoints.length} 个结果</span></div><div className="places-list">{mapPoints.map((place, index) => <button className={`place-card ${selected?.id === place.id ? 'active' : ''}`} key={place.id} onClick={() => setSelected(place)}><div className="rank">{index + 1}</div><div className="place-body"><strong>{place.name}</strong><small>{place.address || '地址未知'}</small><div className="place-meta"><span><Star size={13} fill="currentColor" />{place.rating_known && place.rating != null ? place.rating.toFixed(1) : '未知'}</span><span>{place.distance_meters != null ? `${place.distance_meters}m` : '距离未知'}</span><span>{place.price_known && place.price != null ? `¥${place.price.toFixed(0)}` : '价格未知'}</span></div></div></button>)}{!mapPoints.length && <div className="empty"><Search size={22} /><p>允许定位后发送查询<br />结果会同步显示在地图上</p></div>}</div></aside>
    </main>
  </div>
}

createRoot(document.getElementById('root')!).render(<React.StrictMode><App /></React.StrictMode>)
