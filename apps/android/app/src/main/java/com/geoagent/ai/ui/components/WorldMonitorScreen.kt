package com.geoagent.ai.ui.components

import android.graphics.Color as AndroidColor
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView

/** Hosted World Monitor surface. The repository source is tracked as a reference, while the dashboard stays independently deployable under AGPL-3.0. */
@Composable
fun WorldMonitorScreen(modifier: Modifier = Modifier) {
    val context = LocalContext.current
    Column(modifier = modifier.background(Color(0xFF05080D))) {
        Text("ABYSS-Ω  ·  NOTHING ESCAPES THE EYE.", color = Color(0xFFFF8A65), style = MaterialTheme.typography.labelMedium, modifier = Modifier.padding(horizontal = 14.dp, vertical = 8.dp))
        AndroidView(
            modifier = Modifier.fillMaxSize(),
            factory = {
                WebView(context).apply {
                    setBackgroundColor(AndroidColor.rgb(5, 8, 13))
                    settings.javaScriptEnabled = true
                    settings.domStorageEnabled = true
                    settings.useWideViewPort = true
                    settings.loadWithOverviewMode = false
                    settings.setSupportZoom(false)
                    settings.cacheMode = WebSettings.LOAD_DEFAULT
                    webViewClient = WebViewClient()
                    loadUrl("https://www.worldmonitor.app/dashboard")
                }
            }
        )
    }
}
