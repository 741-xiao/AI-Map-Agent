package com.geoagent.ai.ui.navigation

/** Top-level workspaces exposed by the Android app shell. */
enum class WorkspaceDestination(val label: String, val description: String) {
    NAVIGATE("地图", "MapLibre 实时导航"),
    CHAT("聊天", "Agent 与多模型对话"),
    ROUTES("路线", "路线记录与进度"),
    ABYSS("ABYSS-Ω", "上帝之眼 · 全球态势感知系统"),
    OFFLINE("离线包", "地图、历史和模型管理"),
    SETTINGS("设置", "Endpoint、模型和界面")
}
