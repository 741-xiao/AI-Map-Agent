package com.geoagent.ai

import android.Manifest
import android.app.Activity
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.location.Location
import android.location.LocationListener
import android.location.LocationManager
import android.os.Bundle
import android.os.Looper
import android.speech.RecognizerIntent
import androidx.activity.ComponentActivity
import androidx.activity.compose.BackHandler
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.gestures.detectVerticalDragGestures
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.Send
import androidx.compose.material.icons.filled.AddLocation
import androidx.compose.material.icons.filled.MyLocation
import androidx.compose.material.icons.filled.Mic
import androidx.compose.material.icons.filled.Navigation
import androidx.compose.material.icons.filled.Search
import androidx.compose.material.icons.filled.Send
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.onGloballyPositioned
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.viewinterop.AndroidView
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.compose.ui.unit.dp
import androidx.core.content.ContextCompat
import org.maplibre.android.camera.CameraUpdateFactory as MapLibreCameraUpdateFactory
import org.maplibre.android.geometry.LatLng as MapLibreLatLng
import org.maplibre.android.maps.MapLibreMap
import org.maplibre.android.maps.MapView as MapLibreMapView
import org.maplibre.android.maps.Style
import org.maplibre.android.style.layers.LineLayer
import org.maplibre.android.style.layers.PropertyFactory.lineColor
import org.maplibre.android.style.layers.PropertyFactory.lineWidth
import org.maplibre.android.style.sources.GeoJsonSource
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.tween
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import com.geoagent.ai.ui.components.WorkspaceTabBar
import com.geoagent.ai.ui.components.AbyssSplash
import com.geoagent.ai.ui.components.WorldMonitorScreen
import com.geoagent.ai.ui.components.OfflinePackScreen
import com.geoagent.ai.ui.navigation.WorkspaceDestination

private const val DEFAULT_API_BASE_URL = "https://ai-map-agent.onrender.com"
private const val OPEN_MAP_STYLE_URL = "https://tiles.openfreemap.org/styles/bright"
private const val FALLBACK_MAP_STYLE_JSON = """
{
  "version": 8,
  "sources": {"osm": {"type": "raster", "tiles": ["https://tile.openstreetmap.de/{z}/{x}/{y}.png"], "tileSize": 256, "maxzoom": 19}},
  "layers": [
    {"id": "background", "type": "background", "paint": {"background-color": "#bfe7ff"}},
    {"id": "osm", "type": "raster", "source": "osm"}
  ]
}
"""
private val MAP_QUERY_PATTERN = Regex("附近|餐厅|饭店|美食|路线|导航|地图|位置|公里|地点|搜索|restaurant|route|navigate|directions", RegexOption.IGNORE_CASE)
private fun looksLikeMapQuery(query: String): Boolean = MAP_QUERY_PATTERN.containsMatchIn(query)

private data class MapMarker(
    val id: String,
    val name: String,
    val longitude: Double,
    val latitude: Double,
    val category: String,
    val address: String? = null,
    val rating: Double? = null,
    val price: Double? = null
)
internal data class RoutePoint(val longitude: Double, val latitude: Double)
private data class RouteData(val mode: String, val distanceMeters: Int?, val durationSeconds: Int?, val polyline: List<RoutePoint>)
private data class AgentResponse(val message: String?, val markers: List<MapMarker>, val route: RouteData?)
private data class ChatTurn(val role: String, val content: String)
private data class ChatReply(val message: String, val conversationId: String?, val provider: String?, val model: String?)

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { AbyssAppShell(this) }
    }
}

@Composable
private fun AbyssAppShell(context: Context) {
    var showSplash by remember { mutableStateOf(true) }
    LaunchedEffect(Unit) {
        delay(2600)
        showSplash = false
    }
    if (showSplash) AbyssSplash() else AIMapAgentApp(context)
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun AIMapAgentApp(context: Context) {
    val scope = rememberCoroutineScope()
    var location by remember { mutableStateOf<Location?>(null) }
    var coordinateSystem by remember { mutableStateOf("gcj02") }
    var routeMode by remember { mutableStateOf("driving") }
    val mapLibreNavigation = remember(context) { MapLibreNavigationController(context) }
    var apiBaseUrl by remember { mutableStateOf(loadBackendUrl(context)) }
    var backendDraft by remember { mutableStateOf(apiBaseUrl) }
    var llmProvider by remember { mutableStateOf(loadSetting(context, "llm_provider", "openai")) }
    var llmProtocol by remember { mutableStateOf(loadSetting(context, "llm_protocol", "responses")) }
    var llmModel by remember { mutableStateOf(loadSetting(context, "llm_model")) }
    var llmApiKey by remember { mutableStateOf(loadSetting(context, "llm_api_key")) }
    var llmBaseUrl by remember { mutableStateOf(loadSetting(context, "llm_base_url")) }
    var llmResponsesUrl by remember { mutableStateOf(loadSetting(context, "llm_responses_url")) }
    var agentPreset by remember { mutableStateOf(loadSetting(context, "agent_preset", "general")) }
    var systemPrompt by remember { mutableStateOf(loadSetting(context, "system_prompt")) }
    var conversationId by remember { mutableStateOf<String?>(null) }
    var settingsSaving by remember { mutableStateOf(false) }
    var showBackendDialog by remember { mutableStateOf(false) }
    var workspace by remember { mutableStateOf(WorkspaceDestination.NAVIGATE) }
    var immersiveMap by remember { mutableStateOf(false) }
    var focusRequest by remember { mutableStateOf(0) }
    var locationStatus by remember { mutableStateOf("等待定位授权") }
    var query by remember { mutableStateOf("帮我找附近三公里以内的饭店，推荐几家合适的，并帮我规划路线") }
    var isLoading by remember { mutableStateOf(false) }
    val markers = remember { mutableStateListOf<MapMarker>() }
    var selectedMarker by remember { mutableStateOf<MapMarker?>(null) }
    var route by remember { mutableStateOf<RouteData?>(null) }
    var routeLoading by remember { mutableStateOf(false) }
    var detailText by remember { mutableStateOf<String?>(null) }
    val messages = remember { mutableStateListOf("AI：LibreChat 工作区已就绪。你可以配置任意 OpenAI-compatible Endpoint，或直接开始聊天。") }
    val chatHistory = remember { mutableStateListOf<ChatTurn>() }
    DisposableEffect(mapLibreNavigation) {
        onDispose { mapLibreNavigation.destroy() }
    }

    fun updateLocation(value: Location?) {
        if (value == null) {
            location = null
            locationStatus = "暂未获取到有效位置"
            return
        }
        val ageMs = System.currentTimeMillis() - value.time
        if (ageMs > 120_000L) {
            location = null
            locationStatus = "定位结果已过期，请重新定位"
            return
        }
        val (longitude, latitude) = GeoCoordinate.wgs84ToGcj02(value.longitude, value.latitude)
        val normalized = Location(value).apply { this.longitude = longitude; this.latitude = latitude }
        location = normalized
        coordinateSystem = "gcj02"
        locationStatus = "系统定位已连接 · WGS-84 已转换为 GCJ-02"
    }

    fun startLocation() {
        val fine = ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED
        val coarse = ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED
        if (!fine && !coarse) {
            locationStatus = "需要位置权限才能搜索附近地点"
            return
        }
        locationStatus = "正在获取系统定位"
        readSystemLocation(context, ::updateLocation)
    }

    val requestPermission = rememberLauncherForActivityResult(ActivityResultContracts.RequestMultiplePermissions()) { result ->
        val granted = result[Manifest.permission.ACCESS_FINE_LOCATION] == true || result[Manifest.permission.ACCESS_COARSE_LOCATION] == true
        if (granted) startLocation() else locationStatus = "未获得位置权限，无法查询附近地点"
    }
    val voiceLauncher = rememberLauncherForActivityResult(ActivityResultContracts.StartActivityForResult()) { result ->
        if (result.resultCode == Activity.RESULT_OK) {
            val spoken = result.data?.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS)?.firstOrNull()
            if (!spoken.isNullOrBlank()) query = spoken
        }
    }

    LaunchedEffect(Unit) {
        AgentApiClient.configureBackend(
            apiBaseUrl = apiBaseUrl,
            llmProvider = llmProvider,
            llmProtocol = llmProtocol,
            llmModel = llmModel,
            llmApiKey = llmApiKey,
            llmBaseUrl = llmBaseUrl,
            llmResponsesUrl = llmResponsesUrl
        )
        val fine = ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED
        val coarse = ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED
        if (fine || coarse) startLocation()
        else requestPermission.launch(arrayOf(Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION))
    }


    if (showBackendDialog) {
        AlertDialog(
            onDismissRequest = { if (!settingsSaving) showBackendDialog = false },
            title = { Text("Backend settings") },
            text = { Column(modifier = Modifier.verticalScroll(rememberScrollState())) {
                Text("These settings are sent to the backend you choose. Keep that backend on a trusted network.", style = MaterialTheme.typography.bodySmall)
                Spacer(Modifier.height(8.dp))
                OutlinedTextField(value = backendDraft, onValueChange = { backendDraft = it }, singleLine = true, label = { Text("API Base URL") })
                Spacer(Modifier.height(8.dp))
                Text("Open map stack", style = MaterialTheme.typography.titleSmall)
                Text("MapLibre · OpenStreetMap · Nominatim · OSRM · Valhalla", style = MaterialTheme.typography.bodySmall, color = Color(0xFF64748B))
                Spacer(Modifier.height(8.dp))
                Text("LLM", style = MaterialTheme.typography.titleSmall)
                OutlinedTextField(value = llmProvider, onValueChange = { llmProvider = it }, singleLine = true, label = { Text("Provider") })
                OutlinedTextField(value = llmProtocol, onValueChange = { llmProtocol = it }, singleLine = true, label = { Text("Protocol") })
                OutlinedTextField(value = llmModel, onValueChange = { llmModel = it }, singleLine = true, label = { Text("Model") })
                OutlinedTextField(value = llmApiKey, onValueChange = { llmApiKey = it }, singleLine = true, label = { Text("API Key") }, visualTransformation = PasswordVisualTransformation())
                OutlinedTextField(value = llmBaseUrl, onValueChange = { llmBaseUrl = it }, singleLine = true, label = { Text("Base URL") })
                OutlinedTextField(value = llmResponsesUrl, onValueChange = { llmResponsesUrl = it }, singleLine = true, label = { Text("Responses URL") })
                 Spacer(Modifier.height(8.dp))
                 Text("LibreChat agent", style = MaterialTheme.typography.titleSmall)
                 Text("支持自定义 Endpoint、长对话上下文和 Agent 预设。", style = MaterialTheme.typography.bodySmall, color = Color(0xFF64748B))
                 OutlinedTextField(value = agentPreset, onValueChange = { agentPreset = it }, singleLine = true, label = { Text("Agent preset") })
                 Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                     listOf("general" to "通用", "map_navigator" to "地图", "research" to "研究", "code_assistant" to "代码").forEach { (id, label) ->
                         TextButton(onClick = { agentPreset = id }) { Text(if (agentPreset == id) "[$label]" else label) }
                     }
                 }
                 OutlinedTextField(value = systemPrompt, onValueChange = { systemPrompt = it }, minLines = 3, label = { Text("System prompt") })
            } },
            confirmButton = { TextButton(enabled = !settingsSaving, onClick = {
                val normalizedApiUrl = backendDraft.trim().trimEnd('/')
                apiBaseUrl = normalizedApiUrl
                llmProvider = llmProvider.trim()
                llmProtocol = llmProtocol.trim()
                llmModel = llmModel.trim()
                llmApiKey = llmApiKey.trim()
                llmBaseUrl = llmBaseUrl.trim()
                llmResponsesUrl = llmResponsesUrl.trim()
                context.getSharedPreferences("ai_map_agent", Context.MODE_PRIVATE).edit()
                    .putString("api_base_url", normalizedApiUrl)
                    .putString("llm_provider", llmProvider)
                    .putString("llm_protocol", llmProtocol)
                    .putString("llm_model", llmModel)
                    .putString("llm_api_key", llmApiKey)
                    .putString("llm_base_url", llmBaseUrl)
                    .putString("llm_responses_url", llmResponsesUrl)
                    .putString("agent_preset", agentPreset)
                    .putString("system_prompt", systemPrompt)
                    .apply()
                settingsSaving = true
                scope.launch {
                    val applied = AgentApiClient.configureBackend(normalizedApiUrl, llmProvider, llmProtocol, llmModel, llmApiKey, llmBaseUrl, llmResponsesUrl)
                    settingsSaving = false
                    locationStatus = if (applied) "Settings saved and sent to backend" else "Settings saved locally; backend update failed"
                    showBackendDialog = false
                }
            }) { Text(if (settingsSaving) "Saving..." else "Save") } },
            dismissButton = { TextButton(enabled = !settingsSaving, onClick = { showBackendDialog = false }) { Text("Cancel") } }
        )
    }
    @Composable
    fun AgentConversationPanel() {
                Card(modifier = Modifier.fillMaxWidth().padding(12.dp).navigationBarsPadding(), shape = RoundedCornerShape(18.dp), colors = CardDefaults.cardColors(containerColor = Color.White)) {
                    Column(modifier = Modifier.padding(12.dp)) {
                        Text("LibreChat agent · $agentPreset", style = MaterialTheme.typography.labelSmall, color = Color(0xFF64748B))
                        Spacer(Modifier.height(4.dp))
                        OutlinedTextField(
                            value = query,
                            onValueChange = { query = it },
                            modifier = Modifier.fillMaxWidth(),
                            minLines = 2,
                            label = { Text("告诉 AI 你要去哪里") },
                            leadingIcon = { Icon(Icons.Default.Search, null) },
                            trailingIcon = {
                                IconButton(enabled = !isLoading && query.isNotBlank(), onClick = {
                                    val submittedQuery = query.trim()
                                    messages.add("你：$submittedQuery")
                                    chatHistory.add(ChatTurn("user", submittedQuery))
                                    selectedMarker = null
                                    route = null
                                    detailText = null
                                    isLoading = true
                                    if (!looksLikeMapQuery(submittedQuery)) {
                                        scope.launch {
                                            val reply = AgentApiClient.chat(submittedQuery, apiBaseUrl, chatHistory.dropLast(1), agentPreset, systemPrompt, conversationId)
                                            val answer = reply?.message ?: "暂时无法连接聊天服务，请检查设置里的后端地址。"
                                            conversationId = reply?.conversationId ?: conversationId
                                            isLoading = false
                                            messages.add("AI：$answer")
                                            chatHistory.add(ChatTurn("assistant", answer))
                                        }
                                    } else {
                                        val current = location
                                        if (current == null) {
                                            isLoading = false
                                            messages.add("AI：请先授权位置并重新定位，我才能搜索附近地点。")
                                            startLocation()
                                            return@IconButton
                                        }
                                        scope.launch {
                                            val response = AgentApiClient.execute(submittedQuery, current.latitude, current.longitude, coordinateSystem, current.time, apiBaseUrl)
                                            isLoading = false
                                            response.message?.let {
                                                messages.add("AI：$it")
                                                chatHistory.add(ChatTurn("assistant", it))
                                            }
                                            markers.clear()
                                            markers.addAll(response.markers)
                                            selectedMarker = response.markers.firstOrNull()
                                            route = response.route
                                            detailText = null
                                        }
                                    }
                                }) {
                                    if (isLoading) CircularProgressIndicator(modifier = Modifier.size(20.dp), strokeWidth = 2.dp) else Icon(Icons.AutoMirrored.Filled.Send, "发送")
                                }
                            }
                        )
                        Spacer(Modifier.height(8.dp))
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            TextButton(onClick = {
                                val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
                                    putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                                    putExtra(RecognizerIntent.EXTRA_LANGUAGE, "zh-CN")
                                    putExtra(RecognizerIntent.EXTRA_PROMPT, "请说出你的地点和路线需求")
                                }
                                runCatching { voiceLauncher.launch(intent) }.onFailure { messages.add("AI：当前设备没有可用的语音识别服务。") }
                            }) { Icon(Icons.Default.Mic, null, modifier = Modifier.size(16.dp)); Spacer(Modifier.width(4.dp)); Text("语音输入") }
                            TextButton(onClick = { focusRequest += 1; startLocation() }) { Icon(Icons.Default.MyLocation, null, modifier = Modifier.size(16.dp)); Spacer(Modifier.width(4.dp)); Text("重新定位") }
                            TextButton(onClick = {
                                markers.clear(); selectedMarker = null; route = null; conversationId = null; chatHistory.clear()
                                messages.clear(); messages.add("AI：已开启新会话。")
                            }) { Icon(Icons.Default.AddLocation, null, modifier = Modifier.size(16.dp)); Spacer(Modifier.width(4.dp)); Text("新建会话") }
                            Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                                listOf("driving" to "驾车", "walking" to "步行", "bicycling" to "骑行", "transit" to "公交").forEach { (mode, label) ->
                                    TextButton(onClick = { routeMode = mode; route = null }) { Text(if (routeMode == mode) "[$label]" else label) }
                                }
                            }
                            selectedMarker?.let { marker ->
                                Button(enabled = !routeLoading, onClick = {
                                    val current = location
                                    if (current == null) {
                                        messages.add("AI：当前位置无效或已过期，请先重新定位。")
                                    } else if (System.currentTimeMillis() - current.time > 120_000L) {
                                        location = null
                                        locationStatus = "定位已过期，正在重新定位"
                                        startLocation()
                                        messages.add("AI：当前位置已过期，请等待重新定位。")
                                    } else {
                                        routeLoading = true
                                        scope.launch {
                                            val result = AgentApiClient.route(current.latitude, current.longitude, marker.latitude, marker.longitude, coordinateSystem, routeMode, current.time, apiBaseUrl)
                                            routeLoading = false
                                            if (result.route != null) {
                                                route = result.route
                                                messages.add("AI：路线规划完成，${formatRoute(result.route)}")
                                            } else {
                                                messages.add("AI：路线规划失败，${result.message ?: "上游未返回可用路线"}")
                                            }
                                        }
                                    }
                                }) {
                                    if (routeLoading) CircularProgressIndicator(modifier = Modifier.size(16.dp), strokeWidth = 2.dp)
                                    else Icon(Icons.Default.Navigation, null, modifier = Modifier.size(16.dp))
                                    Spacer(Modifier.width(4.dp)); Text("规划路线")
                                }
                            }
                            if (route != null && selectedMarker != null) {
                                Button(onClick = {
                                    val result = mapLibreNavigation.start(route!!.polyline, route!!.distanceMeters, route!!.durationSeconds, route!!.mode)
                                    if (result.isSuccess) messages.add("MapLibre 实时导航已启动，正在接收位置进度")
                                    else messages.add("MapLibre 导航启动失败：${result.exceptionOrNull()?.message ?: "未知错误"}")
                                }) {
                                    Icon(Icons.Default.Navigation, null, modifier = Modifier.size(16.dp)); Spacer(Modifier.width(4.dp)); Text("启动 MapLibre 导航")
                                }
                            }
                        }
                    }
                }
                if (messages.size > 1) {
                    LazyColumn(modifier = Modifier.fillMaxWidth().height(130.dp).padding(horizontal = 12.dp), reverseLayout = true) {
                        items(messages.asReversed()) { Text(it, modifier = Modifier.padding(vertical = 3.dp), style = MaterialTheme.typography.bodySmall) }
                    }
                }
                if (markers.isNotEmpty()) {
                    LazyColumn(modifier = Modifier.fillMaxWidth().height(130.dp).padding(horizontal = 12.dp)) {
                        items(markers) { marker ->
                            TextButton(onClick = { selectedMarker = marker; route = null; detailText = null }) {
                                Column(modifier = Modifier.fillMaxWidth()) {
                                    Text(marker.name, fontWeight = FontWeight.Bold)
                                    Text(marker.address ?: "地址未知", style = MaterialTheme.typography.labelSmall)
                                }
                            }
                        }
                    }
                }
            }

    MaterialTheme(colorScheme = lightColorScheme(primary = Color(0xFF2563EB), secondary = Color(0xFF0EA5E9))) {
        Surface(modifier = Modifier.fillMaxSize(), color = Color(0xFFF5F7FB)) {
            Column(modifier = Modifier.fillMaxSize()) {
                if (!immersiveMap) TopAppBar(
                    title = {
                        Column(verticalArrangement = Arrangement.spacedBy((-2).dp)) {
                            Text("smooth map agent", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold, color = Color(0xFF0F172A))
                            Text(workspace.description, style = MaterialTheme.typography.labelSmall, color = Color(0xFF64748B))
                        }
                    },
                    actions = {
                        IconButton(onClick = { backendDraft = apiBaseUrl; showBackendDialog = true }) {
                            Icon(Icons.Default.Settings, "Settings", tint = Color(0xFF475569))
                        }
                    },
                    colors = TopAppBarDefaults.topAppBarColors(containerColor = Color.Transparent)
                )
                if (!immersiveMap) WorkspaceTabBar(
                    selected = workspace,
                    onSelected = { destination ->
                        if (destination == WorkspaceDestination.SETTINGS) {
                            backendDraft = apiBaseUrl
                            showBackendDialog = true
                        } else {
                            workspace = destination
                        }
                    }
                )
                Box(modifier = Modifier.weight(1f).fillMaxWidth()) {
                    if (workspace == WorkspaceDestination.ABYSS) {
                        WorldMonitorScreen(Modifier.fillMaxSize())
                    } else if (workspace == WorkspaceDestination.OFFLINE) {
                        OfflinePackScreen(Modifier.fillMaxSize())
                    } else {
                    Surface(
                        modifier = Modifier.align(Alignment.TopEnd).padding(12.dp),
                        shape = RoundedCornerShape(50),
                        color = Color(0xCC111C2B),
                        shadowElevation = 8.dp
                    ) {
                        TextButton(onClick = { immersiveMap = !immersiveMap }) {
                            Text(if (immersiveMap) "退出沉浸" else "沉浸地图", color = Color(0xFF00D9FF))
                        }
                    }
                    MapCanvas(
                        currentLocation = location,
                        routePoints = route?.polyline.orEmpty(),
                        onMapTap = { longitude, latitude ->
                            messages.add("已选择地图位置 %.6f, %.6f，可继续查询".format(longitude, latitude))
                        }
                    )
                    Card(
                        modifier = Modifier.align(Alignment.TopStart).padding(16.dp),
                        shape = RoundedCornerShape(20.dp),
                        colors = CardDefaults.cardColors(containerColor = Color.White.copy(alpha = 0.96f)),
                        elevation = CardDefaults.cardElevation(defaultElevation = 8.dp)
                    ) {
                        Row(modifier = Modifier.padding(horizontal = 14.dp, vertical = 12.dp), verticalAlignment = Alignment.CenterVertically) {
                            Box(modifier = Modifier.size(38.dp).background(Color(0xFFE8F0FF), CircleShape), contentAlignment = Alignment.Center) {
                                Icon(Icons.Default.MyLocation, null, tint = Color(0xFF2563EB), modifier = Modifier.size(20.dp))
                            }
                            Spacer(Modifier.width(10.dp))
                            Column(modifier = Modifier.width(156.dp)) {
                                Text(if (location != null) "定位已连接" else "等待定位", style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.SemiBold, color = Color(0xFF0F172A))
                                Text(if (location != null) "实时位置已就绪" else "开启权限后开始探索", style = MaterialTheme.typography.labelSmall, color = Color(0xFF64748B))
                            }
                            TextButton(onClick = { focusRequest += 1; startLocation() }, contentPadding = androidx.compose.foundation.layout.PaddingValues(horizontal = 4.dp)) {
                                Text("更新", color = Color(0xFF2563EB), fontWeight = FontWeight.SemiBold)
                            }
                        }
                    }
                    if (markers.isNotEmpty()) {
                        Surface(modifier = Modifier.align(Alignment.TopEnd).padding(16.dp), shape = RoundedCornerShape(50), color = Color(0xFF0F172A).copy(alpha = 0.88f), shadowElevation = 6.dp) {
                            Text("${markers.size} 个地点", modifier = Modifier.padding(horizontal = 14.dp, vertical = 9.dp), style = MaterialTheme.typography.labelMedium, color = Color.White, fontWeight = FontWeight.SemiBold)
                        }
                    }
                    selectedMarker?.let { marker ->
                        Card(modifier = Modifier.align(Alignment.BottomStart).padding(16.dp), colors = CardDefaults.cardColors(containerColor = Color.White.copy(alpha = 0.97f)), shape = RoundedCornerShape(18.dp), elevation = CardDefaults.cardElevation(defaultElevation = 10.dp)) {
                            Column(modifier = Modifier.padding(14.dp)) {
                                Text(marker.name, fontWeight = FontWeight.Bold, color = Color(0xFF0F172A))
                                Text(marker.address ?: "地址未知", style = MaterialTheme.typography.labelSmall, color = Color(0xFF64748B))
                                Text(detailText ?: "可查询地点详情", style = MaterialTheme.typography.labelSmall, color = Color(0xFF64748B))
                                TextButton(onClick = { scope.launch { detailText = AgentApiClient.detail(marker.id, apiBaseUrl) ?: "暂无详情或查询失败" } }, contentPadding = androidx.compose.foundation.layout.PaddingValues(horizontal = 0.dp)) { Text("查看详情", color = Color(0xFF2563EB)) }
                            }
                        }
                    }
                }
                }
                    DraggableBottomSheet(modifier = Modifier.fillMaxSize()) {
                        AgentConversationPanel()
                    }
        }
    }
}
}

@Composable
private fun MapCanvas(currentLocation: Location?, routePoints: List<RoutePoint>, onMapTap: (Double, Double) -> Unit) {
    MapLibreMapCanvas(currentLocation, routePoints, onMapTap)
}

private enum class SheetDock { COLLAPSED, HALF, EXPANDED }

@Composable
private fun DraggableBottomSheet(
    modifier: Modifier = Modifier,
    content: @Composable ColumnScope.() -> Unit
) {
    val scope = rememberCoroutineScope()
    var containerHeight by remember { mutableStateOf(0) }
    var dock by remember { mutableStateOf(SheetDock.HALF) }
    val offset = remember { Animatable(0f) }
    val anchors = if (containerHeight > 0) {
        mapOf(
            SheetDock.EXPANDED to 0f,
            SheetDock.HALF to containerHeight * 0.48f,
            SheetDock.COLLAPSED to containerHeight * 0.82f
        )
    } else emptyMap()

    fun settle(next: SheetDock) {
        dock = next
        anchors[next]?.let { target -> scope.launch { offset.animateTo(target, tween(260)) } }
    }

    LaunchedEffect(containerHeight) {
        if (containerHeight > 0 && offset.value == 0f) offset.snapTo(containerHeight * 0.48f)
    }
    BackHandler(enabled = dock != SheetDock.COLLAPSED) { settle(if (dock == SheetDock.EXPANDED) SheetDock.HALF else SheetDock.COLLAPSED) }

    Box(modifier.fillMaxSize().onGloballyPositioned { containerHeight = it.size.height }) {
        Surface(
            modifier = Modifier
                .align(Alignment.BottomCenter)
                .fillMaxWidth()
                .fillMaxHeight(0.92f)
                .offset { androidx.compose.ui.unit.IntOffset(0, offset.value.toInt()) }
                .imePadding()
                .navigationBarsPadding(),
            shape = RoundedCornerShape(topStart = 24.dp, topEnd = 24.dp),
            color = Color(0xF7111C2B),
            shadowElevation = 18.dp
        ) {
            Column(Modifier.fillMaxSize()) {
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .pointerInput(containerHeight) {
                            detectVerticalDragGestures(
                                onVerticalDrag = { change, dragAmount ->
                                    val min = anchors[SheetDock.EXPANDED] ?: 0f
                                    val max = anchors[SheetDock.COLLAPSED] ?: 0f
                                    scope.launch { offset.snapTo((offset.value + dragAmount).coerceIn(min, max)) }
                                },
                                onDragEnd = {
                                    val current = offset.value
                                    val nearest = anchors.minByOrNull { kotlin.math.abs(it.value - current) }?.key ?: SheetDock.HALF
                                    settle(nearest)
                                }
                            )
                        }
                        .padding(horizontal = 14.dp, vertical = 8.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Box(Modifier.width(38.dp).height(4.dp).background(Color(0xFF4B637D), RoundedCornerShape(50)))
                    Spacer(Modifier.width(10.dp))
                    Text("LibreChat Agent", color = Color(0xFFE5F7FF), style = MaterialTheme.typography.labelLarge, modifier = Modifier.weight(1f))
                    TextButton(onClick = { settle(if (dock == SheetDock.EXPANDED) SheetDock.HALF else SheetDock.EXPANDED) }) {
                        Text(if (dock == SheetDock.EXPANDED) "收起" else "展开", color = Color(0xFF00D9FF))
                    }
                }
                Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState())) { content() }
            }
        }
    }
}

@Composable
private fun MapLibreMapCanvas(currentLocation: Location?, routePoints: List<RoutePoint>, onMapTap: (Double, Double) -> Unit) {
    val context = LocalContext.current
    val mapView = remember(context) { MapLibreMapView(context) }
    val lifecycleOwner = LocalLifecycleOwner.current
    AndroidView(factory = {
        mapView.apply {
            setBackgroundColor(android.graphics.Color.rgb(191, 231, 255))
            onCreate(null)
            // Compose can attach after the Activity has already emitted ON_START/ON_RESUME.
            // Start the MapView explicitly so the first frame is rendered on a warm Activity.
            onStart()
            onResume()
            getMapAsync { map ->
                // Start over mainland China so a cold start always shows a useful region.
                map.moveCamera(MapLibreCameraUpdateFactory.newLatLngZoom(MapLibreLatLng(35.86, 104.19), 4.3))
                map.addOnMapClickListener { point -> onMapTap(point.longitude, point.latitude); true }
                map.setStyle(Style.Builder().fromJson(FALLBACK_MAP_STYLE_JSON)) { fallback ->
                    updateMapLibreRoute(map, fallback, routePoints, currentLocation)
                    map.setStyle(Style.Builder().fromUri(OPEN_MAP_STYLE_URL)) { style ->
                        updateMapLibreRoute(map, style, routePoints, currentLocation)
                    }
                }
                mapView.postDelayed({
                    if (map.style == null) map.setStyle(Style.Builder().fromJson(FALLBACK_MAP_STYLE_JSON)) { style -> updateMapLibreRoute(map, style, routePoints, currentLocation) }
                }, 8_000L)
            }
        }
    }, modifier = Modifier.fillMaxSize(), update = { view ->
        view.getMapAsync { map -> map.style?.let { style -> updateMapLibreRoute(map, style, routePoints, currentLocation) } }
    })
    DisposableEffect(mapView, lifecycleOwner) {
        val observer = LifecycleEventObserver { _, event ->
            when (event) {
                Lifecycle.Event.ON_START -> mapView.onStart()
                Lifecycle.Event.ON_RESUME -> mapView.onResume()
                Lifecycle.Event.ON_PAUSE -> mapView.onPause()
                Lifecycle.Event.ON_STOP -> mapView.onStop()
                Lifecycle.Event.ON_DESTROY -> mapView.onDestroy()
                else -> Unit
            }
        }
        lifecycleOwner.lifecycle.addObserver(observer)
        onDispose {
            lifecycleOwner.lifecycle.removeObserver(observer)
            mapView.onPause()
            mapView.onStop()
            mapView.onDestroy()
        }
    }
}

private fun updateMapLibreRoute(map: MapLibreMap, style: Style, routePoints: List<RoutePoint>, currentLocation: Location?) {
    val sourceId = "agent-route-source"
    val layerId = "agent-route-layer"
    if (routePoints.size > 1) {
        val geometry = routeGeoJson(routePoints)
        val existing = style.getSourceAs<GeoJsonSource>(sourceId)
        if (existing == null) {
            style.addSource(GeoJsonSource(sourceId, geometry))
            style.addLayer(LineLayer(layerId, sourceId).withProperties(lineColor("#2563EB"), lineWidth(6f)))
        } else {
            existing.setGeoJson(geometry)
        }
    }
    currentLocation?.let { location ->
        map.animateCamera(MapLibreCameraUpdateFactory.newLatLngZoom(MapLibreLatLng(location.latitude, location.longitude), 14.0))
    } ?: routePoints.firstOrNull()?.let { point ->
        map.animateCamera(MapLibreCameraUpdateFactory.newLatLngZoom(MapLibreLatLng(point.latitude, point.longitude), 13.0))
    }
}

private fun routeGeoJson(routePoints: List<RoutePoint>): String {
    val coordinates = JSONArray()
    routePoints.forEach { point -> coordinates.put(JSONArray().put(point.longitude).put(point.latitude)) }
    return JSONObject()
        .put("type", "Feature")
        .put("properties", JSONObject())
        .put("geometry", JSONObject().put("type", "LineString").put("coordinates", coordinates))
        .toString()
}

private fun loadBackendUrl(context: Context): String {
    val preferences = context.getSharedPreferences("ai_map_agent", Context.MODE_PRIVATE)
    val saved = preferences.getString("api_base_url", null)?.trim()?.trimEnd('/')
    val compiled = BuildConfig.API_BASE_URL.trim().trimEnd('/')
    val legacyUrls = setOf("http://10.0.2.2:8000", "http://localhost:8000", "http://127.0.0.1:8000")
    return when {
        saved.isNullOrBlank() || saved in legacyUrls -> if (compiled in legacyUrls || compiled.isBlank()) DEFAULT_API_BASE_URL else compiled
        else -> saved
    }
}


private fun loadSetting(context: Context, name: String, fallback: String = ""): String = context.getSharedPreferences("ai_map_agent", Context.MODE_PRIVATE).getString(name, fallback).orEmpty()

private fun formatRoute(route: RouteData): String {
    val distance = route.distanceMeters?.let { "${(it / 1000.0).formatOne()} 公里" } ?: "距离未知"
    val duration = route.durationSeconds?.let { "${(it / 60.0).formatOne()} 分钟" } ?: "时间未知"
    val geometry = if (route.polyline.size > 1) "已返回路线几何" else "上游未返回连续路线几何"
    return "$distance，$duration，$geometry"
}

private fun Double.formatOne(): String = String.format(java.util.Locale.US, "%.1f", this)

private fun readSystemLocation(context: Context, onResult: (Location?) -> Unit) {
    val fine = ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED
    val coarse = ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED
    if (!fine && !coarse) { onResult(null); return }
    val manager = context.getSystemService(Context.LOCATION_SERVICE) as LocationManager
    val value = listOf(LocationManager.GPS_PROVIDER, LocationManager.NETWORK_PROVIDER).mapNotNull { runCatching { manager.getLastKnownLocation(it) }.getOrNull() }.maxByOrNull { it.time }
    if (value != null && System.currentTimeMillis() - value.time <= 120_000L) { onResult(value); return }
    onResult(null)
    runCatching {
        val listener = object : LocationListener {
            override fun onLocationChanged(location: Location) {
                manager.removeUpdates(this)
                onResult(location)
            }
        }
        manager.requestLocationUpdates(LocationManager.NETWORK_PROVIDER, 0L, 0f, listener, Looper.getMainLooper())
    }
}

private object AgentApiClient {
    suspend fun configureBackend(
        apiBaseUrl: String,
        llmProvider: String,
        llmProtocol: String,
        llmModel: String,
        llmApiKey: String,
        llmBaseUrl: String,
        llmResponsesUrl: String
    ): Boolean = withContext(Dispatchers.IO) {
        runCatching {
            val connection = (URL(apiBaseUrl.trimEnd('/') + "/api/v1/config").openConnection() as HttpURLConnection).apply {
                requestMethod = "POST"
                connectTimeout = 8_000
                readTimeout = 12_000
                doOutput = true
                setRequestProperty("Content-Type", "application/json")
            }
            val body = JSONObject().apply {
                put("map_provider", "osm")
                put("llm_provider", llmProvider.ifBlank { JSONObject.NULL })
                put("llm_protocol", llmProtocol.ifBlank { JSONObject.NULL })
                put("llm_model", llmModel.ifBlank { JSONObject.NULL })
                put("llm_api_key", llmApiKey.ifBlank { JSONObject.NULL })
                put("llm_base_url", llmBaseUrl.ifBlank { JSONObject.NULL })
                put("llm_responses_url", llmResponsesUrl.ifBlank { JSONObject.NULL })
            }.toString()
            connection.outputStream.use { it.write(body.toByteArray()) }
            connection.responseCode in 200..299
        }.getOrDefault(false)
    }

    suspend fun chat(
        query: String,
        baseUrl: String,
        history: List<ChatTurn>,
        agent: String,
        systemPrompt: String,
        conversationId: String?
    ): ChatReply? = withContext(Dispatchers.IO) {
        runCatching {
            val connection = (URL(baseUrl.trimEnd('/') + "/api/v1/chat").openConnection() as HttpURLConnection).apply {
                requestMethod = "POST"
                connectTimeout = 8_000
                readTimeout = 45_000
                doOutput = true
                setRequestProperty("Content-Type", "application/json")
            }
            val turns = JSONArray().apply {
                history.takeLast(36).forEach { turn ->
                    put(JSONObject().put("role", turn.role).put("content", turn.content))
                }
            }
            val body = JSONObject()
                .put("query", query)
                .put("messages", turns)
                .put("agent", agent.ifBlank { "general" })
                .put("system_prompt", systemPrompt.ifBlank { JSONObject.NULL })
                .put("conversation_id", conversationId ?: JSONObject.NULL)
            connection.outputStream.use { it.write(body.toString().toByteArray()) }
            val code = connection.responseCode
            val responseText = (if (code in 200..299) connection.inputStream else connection.errorStream)?.bufferedReader()?.use { it.readText() } ?: ""
            if (code !in 200..299) null else JSONObject(responseText).let {
                val message = it.optString("message").ifBlank { return@let null }
                ChatReply(message, it.optString("conversation_id").ifBlank { null }, it.optString("provider").ifBlank { null }, it.optString("model").ifBlank { null })
            }
        }.getOrNull()
    }

    suspend fun execute(query: String, latitude: Double, longitude: Double, coordinateSystem: String, locationTimestamp: Long, baseUrl: String): AgentResponse = withContext(Dispatchers.IO) {
        runCatching {
            val connection = (URL(baseUrl.trimEnd('/') + "/api/v1/agent/execute").openConnection() as HttpURLConnection).apply { requestMethod = "POST"; connectTimeout = 8_000; readTimeout = 20_000; doOutput = true; setRequestProperty("Content-Type", "application/json") }
            val body = JSONObject().apply { put("query", query); put("latitude", latitude); put("longitude", longitude); put("coordinate_system", coordinateSystem); put("location_timestamp_ms", locationTimestamp) }.toString()
            connection.outputStream.use { it.write(body.toByteArray()) }
            val responseText = (if (connection.responseCode in 200..299) connection.inputStream else connection.errorStream)?.bufferedReader()?.use { it.readText() } ?: ""
            if (connection.responseCode !in 200..299) return@withContext AgentResponse("后端请求失败（HTTP ${connection.responseCode}）", emptyList(), null)
            val json = JSONObject(responseText); val result = json.optJSONObject("result") ?: json; val array = result.optJSONArray("markers") ?: JSONArray()
            val parsed = buildList { for (i in 0 until array.length()) { val item = array.optJSONObject(i) ?: continue; add(MapMarker(item.optString("id", i.toString()), item.optString("name", "未命名地点"), item.optDouble("longitude"), item.optDouble("latitude"), item.optString("category", "POI"), item.optString("address").ifBlank { null }, if (item.has("rating") && !item.isNull("rating")) item.optDouble("rating") else null, if (item.has("price") && !item.isNull("price")) item.optDouble("price") else null)) } }
            val routeJson = result.optJSONObject("route"); val route = routeJson?.let { r -> val points = buildList { val p = r.optJSONArray("polyline") ?: JSONArray(); for (i in 0 until p.length()) { val item = p.optJSONObject(i) ?: continue; add(RoutePoint(item.optDouble("longitude"), item.optDouble("latitude"))) } }; RouteData(r.optString("mode"), r.optInt("distance_meters").takeIf { r.has("distance_meters") && !r.isNull("distance_meters") }, r.optInt("duration_seconds").takeIf { r.has("duration_seconds") && !r.isNull("duration_seconds") }, points) }
            AgentResponse(result.optString("summary").ifBlank { "已完成查询" }, parsed, route)
        }.getOrElse { AgentResponse("暂时无法连接后端：${it.message ?: "未知错误"}", emptyList(), null) }
    }
    suspend fun route(originLat: Double, originLon: Double, destinationLat: Double, destinationLon: Double, coordinateSystem: String, mode: String, locationTimestamp: Long, baseUrl: String): AgentResponse = withContext(Dispatchers.IO) {
        runCatching {
            val connection = (URL(baseUrl.trimEnd('/') + "/api/v1/route").openConnection() as HttpURLConnection).apply { requestMethod = "POST"; connectTimeout = 8_000; readTimeout = 20_000; doOutput = true; setRequestProperty("Content-Type", "application/json") }
            val body = JSONObject().apply {
                put("origin", JSONObject().put("latitude", originLat).put("longitude", originLon))
                put("destination", JSONObject().put("latitude", destinationLat).put("longitude", destinationLon))
                put("mode", mode)
                put("coordinate_system", coordinateSystem)
                put("location_timestamp_ms", locationTimestamp)
            }.toString()
            connection.outputStream.use { it.write(body.toByteArray()) }
            val responseText = (if (connection.responseCode in 200..299) connection.inputStream else connection.errorStream)?.bufferedReader()?.use { it.readText() } ?: ""
            if (connection.responseCode !in 200..299) return@withContext AgentResponse("路线接口失败（HTTP ${connection.responseCode}）", emptyList(), null)
            val json = JSONObject(responseText)
            val points = buildList {
                val array = json.optJSONArray("polyline") ?: JSONArray()
                for (i in 0 until array.length()) {
                    val item = array.optJSONObject(i) ?: continue
                    add(RoutePoint(item.optDouble("longitude"), item.optDouble("latitude")))
                }
            }
            val route = RouteData(json.optString("mode", "driving"), json.optInt("distance_meters").takeIf { json.has("distance_meters") && !json.isNull("distance_meters") }, json.optInt("duration_seconds").takeIf { json.has("duration_seconds") && !json.isNull("duration_seconds") }, points)
            AgentResponse(null, emptyList(), route)
        }.getOrElse { AgentResponse("路线请求异常：${it.message ?: "未知错误"}", emptyList(), null) }
    }

    suspend fun detail(id: String, baseUrl: String): String? = withContext(Dispatchers.IO) { runCatching { val connection = URL(baseUrl.trimEnd('/') + "/api/v1/places/detail?id=" + java.net.URLEncoder.encode(id, "UTF-8")).openConnection() as HttpURLConnection; connection.connectTimeout = 8_000; connection.readTimeout = 15_000; if (connection.responseCode !in 200..299) return@withContext null; val json = JSONObject(connection.inputStream.bufferedReader().use { it.readText() }); json.optString("info").ifBlank { json.toString() } }.getOrNull() }
}
