package com.geoagent.ai.ui.components

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import com.geoagent.ai.OfflineMapPackManager
import com.geoagent.ai.OfflinePackProgress

@Composable
fun OfflinePackScreen(modifier: Modifier = Modifier) {
    val context = LocalContext.current
    val manager = remember(context) { OfflineMapPackManager(context) }
    val progress = remember { mutableStateListOf<OfflinePackProgress>() }
    DisposableEffect(manager) {
        manager.list { items ->
            progress.clear()
            progress.addAll(items)
        }
        onDispose { }
    }
    val stateFor = { id: String -> progress.firstOrNull { it.id == id }?.state ?: "未下载" }
    Column(modifier = modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text("离线数据包", color = Color(0xFF00D9FF), style = MaterialTheme.typography.headlineSmall)
        Text("中国大陆概览与全球低缩放地图使用 MapLibre OfflineManager。历史情报和模型保持按需下载，避免安装包填充无效数据。", color = Color(0xFFB7C7D9), style = MaterialTheme.typography.bodySmall)
        LazyColumn(verticalArrangement = Arrangement.spacedBy(10.dp)) {
            item { OfflinePackCard("china-overview", "中国大陆地图概览", "缩放 2–8 · 预计 150–250MB", stateFor("china-overview")) { manager.downloadChinaOverview { item -> progress.removeAll { it.id == item.id }; progress.add(item) } } }
            item { OfflinePackCard("global-overview", "全球低缩放地图", "缩放 0–4 · 预计 80–160MB", stateFor("global-overview")) { manager.downloadGlobalOverview { item -> progress.removeAll { it.id == item.id }; progress.add(item) } } }
            item { OfflinePackCard("worldmonitor-history", "World Monitor 历史情报", "最近 30 天 · 需要配置数据包源", "按需下载") {} }
            item { OfflinePackCard("offline-model", "离线模型", "不内置模型 · 由用户选择并下载", "未配置") {} }
        }
        Spacer(Modifier.height(4.dp))
        Text("离线包会写入应用私有存储，删除应用后会被系统清理。地图缓存上限为 600MB。", color = Color(0xFF8394A8), style = MaterialTheme.typography.labelSmall)
    }
}

@Composable
private fun OfflinePackCard(id: String, title: String, subtitle: String, state: String, onDownload: () -> Unit) {
    Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF111C2B))) {
        Column(Modifier.fillMaxWidth().padding(14.dp)) {
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                Column(Modifier.weight(1f)) {
                    Text(title, color = Color.White, style = MaterialTheme.typography.titleMedium)
                    Text(subtitle, color = Color(0xFF91A4BA), style = MaterialTheme.typography.bodySmall)
                }
                Text(state, color = if (state == "complete") Color(0xFF00E676) else Color(0xFFFFB199), style = MaterialTheme.typography.labelMedium)
            }
            if (state == "未下载") {
                Spacer(Modifier.height(8.dp))
                Button(onClick = onDownload) { Text("下载") }
            }
        }
    }
}
