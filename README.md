# AI Map Agent

AI Map Agent 是一个前后端一体的地图旅行智能体，默认使用 OpenStreetMap 数据，支持可替换的地图引擎、LLM、长期记忆和 MapLibre 地图展示。

地图数据默认使用 OpenStreetMap 适配层。Nominatim 负责地址搜索，Overpass 负责周边设施，OSRM 负责驾车路线，Valhalla 负责步行、骑行和公交路线。高德仍可通过 `MAP_PROVIDER=amap` 保留，`MAP_PROVIDER=auto` 会在 OSM 失败时回退高德。

## 结构

- `backend/` FastAPI 编排层，包含规划器、工具执行器、AMap Web/MCP 适配器、LLM 适配器、结果评估和 SQLite 长期记忆。
- `apps/web/` React + TypeScript + MapLibre GL JS，支持定位、路线绘制、主题、强调色、搜索半径和后端地址自定义。
- `apps/android/` Kotlin + Jetpack Compose，使用 MapLibre Native 和 MapLibre Navigation Core，集成实时定位、路线进度与聊天工作区。
- Android 聊天工作区提供 LibreChat 核心移动能力，支持自定义 OpenAI-compatible Endpoint、Responses API、长对话上下文和 Agent 预设。完整 LibreChat 的 Node、MongoDB、文件存储和代码沙箱保持为独立部署能力。
- `specs/architecture_design.md` 前后端架构、接口不变量和安全检查。
- `references/UPSTREAM_SOURCES.md` 上游仓库、提交版本和采用决策。下载的源码位于 `references/upstream/`，不进入产品构建。

## 启动

### 后端

```powershell
cd backend
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:PYTHONPATH = (Get-Location).Parent.Path
.\.venv\Scripts\uvicorn.exe backend.api.main:app --reload --port 8000
```

复制 `.env.example` 为 `.env`，需要真实高德查询时设置 `AMAP_WEB_KEY`。没有 key 时，健康检查、规则规划和测试仍可运行。

### Web

```powershell
cd apps/web
npm install
npm run dev
```

Web 端默认打开 `http://localhost:5173`。设置面板中的配置只写入浏览器本地存储，key 不会回传到前端构建产物。

### Android

```powershell
cd apps/android
.\gradlew.bat test --no-daemon -PaiMapBuildDir=C:/AIMapAgentBuild
.\gradlew.bat assembleDebug --no-daemon -PaiMapBuildDir=C:/AIMapAgentBuild
```

没有 AMap Android Key 时，Android 会使用 MapLibre Native 渲染路线，并通过 MapLibre Navigation Core 接收实时位置进度和偏航检测。接入细节见 `docs/ANDROID_MAPLIBRE_NAVIGATION.md`。Release 构建产物默认是未签名 APK。

模拟器后端地址默认是 `http://10.0.2.2:8000`。实体设备请在构建前设置 `AI_MAP_API_BASE_URL` 为局域网或 HTTPS 地址。

## 测试和验证

```powershell
.\backend\.venv\Scripts\python.exe -m pytest -q
cd apps/web; npm run build
```

属性测试使用 Hypothesis，入口在 `backend/tests/test_properties.py`。已修复的路由重复点、错误 MCP payload、POI 地址数组、LLM 参数校验和无 key 测试污染都通过公开接口测试覆盖。

性能优化采用连接池、MCP 工具发现缓存、有限结果集和 MapLibre GPU 渲染。性能提升会以同一环境下的基准结果为准，不在没有测量时宣称固定倍数。

## Render 免费部署

仓库根目录的 `render.yaml` 可以从 GitHub 创建免费的 Docker Web Service。部署步骤见 `docs/RENDER_DEPLOY.md`。Render 免费服务会在 15 分钟无请求后休眠，SQLite 文件会在重启、重新部署或休眠后丢失，因此长期记忆上线前应切换到 Render Postgres。

## 上游源码

执行 `scripts/fetch-upstream.ps1` 可刷新六个上游仓库的浅克隆。请先阅读各仓库许可证，再把需要的代码复制到产品模块。
