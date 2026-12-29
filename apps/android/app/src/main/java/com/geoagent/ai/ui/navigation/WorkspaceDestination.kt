package com.geoagent.ai.ui.navigation

/** Top-level workspaces exposed by the Android app shell. */
enum class WorkspaceDestination(val label: String, val description: String) {
    NAVIGATE("地图", "MapLibre 实时导航"),
    CHAT("聊天", "Agent 与多模型对话"),
    ROUTES("路线", "路线记录与进度"),
    SETTINGS("设置", "Endpoint、模型和界面")
}
