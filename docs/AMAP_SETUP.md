# 高德 Android Key 配置

## 当前 Android 应用参数

- applicationId：`com.geoagent.ai`
- Android 工程：`apps/android`
- 调试签名文件：`%USERPROFILE%\\.android\\debug.keystore`
- 调试签名别名：`AndroidDebugKey`
- 调试版 SHA1：`8A:72:9E:A3:63:30:47:C8:CB:71:99:F0:DA:52:9B:7D:12:CD:CD:94`
- 调试版 SHA-256：`4B:6C:3E:51:42:75:81:A5:82:E1:F3:BA:EE:94:4D:63:84:77:2B:1D:09:4B:E3:38:03:32:A4:B1:9B:17:66:98`
- 发布版 SHA1：暂未生成。`signingReport` 的 release 配置为 `null`，当前没有发布密钥。

## 高德开放平台填写方式

在高德开放平台创建 Android 类型 Key，填写：

1. 应用名称：`AI Map Agent`
2. Package Name：`com.geoagent.ai`
3. SHA1：先填写调试版 SHA1。发布包准备上线时，再添加发布版 SHA1，或者按平台要求创建单独的发布 Key。
4. Android Key 只放在 Android 客户端安全配置中。高德 Web 服务 Key 只能放在后端环境变量 `AMAP_WEB_KEY`，不能写入 Android 代码或提交 Git。

高德 Web 服务与 Android SDK 使用的 Key 类型和权限不同。Web 服务 Key 不能直接替代 Android Key。

## 生成发布签名

发布签名密码必须由项目负责人设置。PowerShell 脚本会交互式询问密码，不会把密码写入仓库：

```powershell
cd apps/android
..\\..\\scripts\\create-release-keystore.ps1
```

脚本生成 `apps/android/keystore/ai-map-agent-release.jks`，并在本机用户目录生成 `keystore.properties`。这些文件已加入 `.gitignore`。生成后执行：

```powershell
.\\gradlew.bat signingReport
```

将新的 release SHA1 添加到高德 Android Key 后，再配置 `AI_MAP_RELEASE_STORE_PASSWORD`、`AI_MAP_RELEASE_KEY_PASSWORD`，或者使用本机 `keystore.properties`。仓库不会包含任何签名密码。

## 已执行验证

```text
./gradlew.bat signingReport
BUILD SUCCESSFUL
Variant: debug
Variant: release -> Config: null, Store: null, Alias: null
```

## 官方文档依据

- Android Key 创建与 Package/SHA1 填写：[高德 Android SDK 获取 Key](https://lbs.amap.com/api/android-sdk/guide/create-project/get-key)
- Android SDK Gradle 集成：[高德 Android SDK Android Studio 配置工程](https://lbs.amap.com/api/android-sdk/guide/create-project/android-studio-create-project/)
- Web 服务地理/逆地理编码：[高德 Web Service API](https://lbs.amap.com/api/webservice/guide/api/georegeo/)
- 官方 MCP 能力与接口：[高德地图 MCP Server](https://lbs.amap.com/api/mcp-server/)
- MCP Streamable HTTP 快速接入：[高德 MCP Server 快速接入](https://lbs.amap.com/api/mcp-server/gettingstarted)

## 当前 Release 签名复用方式

项目不会复制或重新生成发布签名。Gradle 默认复用：

```text
D:\GeoAgent-Release-Signing\geoagent-release.jks
```

签名密码只从当前 Gradle 进程的环境变量读取：

- `GEOAGENT_RELEASE_STORE_PASSWORD`
- `GEOAGENT_RELEASE_KEY_PASSWORD`
- `GEOAGENT_RELEASE_KEY_ALIAS`，默认 `geoagent`
- `GEOAGENT_RELEASE_KEYSTORE`，默认上面的原件路径

密码不会写入 `keystore.properties`、源码、日志或 Git。使用以下脚本时，密码只存在于脚本进程内：

```powershell
.\scripts\read-release-fingerprint.ps1
.\scripts\build-signed-release.ps1
```

备份原件位于：

```text
E:\GeoAgent-Release-Signing-Backup\geoagent-release.jks
```

建议再做一份离线加密备份，并保存 Keystore 密码和别名。签名原件、备份和密码需要分开保管。

## Android SDK 集成

已接入官方 AMap 导航合包依赖：

```text
com.amap.api:navi-3dmap-location-search:10.0.700_3dmap10.0.700_loc6.4.5_sea9.7.2
```

该合包包含 3D 地图、定位、搜索和导航能力。应用启动时执行地图、定位和导航隐私合规初始化，Android Key 通过 `AMAP_ANDROID_KEY` 环境变量注入 Manifest 和 BuildConfig。配置 Key 后，Compose 页面会使用真实 AMap `MapView`，未配置时保留离线可编译的交互地图回退界面。

## Verified release certificate

- Keystore file: `D:\GeoAgent-Release-Signing\geoagent-release.jks`
- Format: `PKCS12`
- Alias: `geoagent`
- Release SHA1 certificate fingerprint: `04:3F:7E:AC:C5:25:0C:B9:10:85:FE:2A:6F:CE:95:6A:B5:9C:8D:B4`
- Release SHA256 certificate fingerprint: `44:45:0A:CD:50:EB:35:41:51:2D:5C:DB:C8:67:AF:FB:3D:4D:05:9C:64:FC:B4:2D:A0:0A:F5:E6:AA:6D:36:57`

These are certificate fingerprints obtained from `keytool`, separate from the Keystore file hash.

## One-time Android Key injection

The project reads `AMAP_ANDROID_KEY` only from the current Gradle process. The source Manifest contains a placeholder and no raw key.

Prepared script:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\build-amap-debug-once.ps1 -AmapKeyFile D:\restricted\geoagent_android_key.txt
```

The key file must be outside the shared project directory. The script reads it in memory, runs Gradle with `--no-daemon`, builds the debug APK, clears the process variable in `finally`, and does not print the key. A process-only environment value can also be used instead of `-AmapKeyFile`.

The Android SDK requires the Android Key in application metadata. A successfully injected APK therefore contains the Key in its packaged Manifest and the Key can be extracted by someone who has the APK. The workflow keeps the raw Key out of source, project files, logs, and Git. It cannot make an Android client-side Key secret after packaging.
