package com.geoagent.ai.ui.components

import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.geoagent.ai.R

@Composable
fun AbyssSplash() {
    Box(
        modifier = Modifier.fillMaxSize().background(Color(0xFF05080D)),
        contentAlignment = Alignment.Center
    ) {
        Column(
            modifier = Modifier.fillMaxWidth().padding(horizontal = 22.dp),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            Image(
                painter = painterResource(R.drawable.abyss_omega_eye),
                contentDescription = "ABYSS-Ω",
                modifier = Modifier.fillMaxWidth().clip(RoundedCornerShape(18.dp)),
                contentScale = ContentScale.Crop
            )
            Spacer(Modifier.height(24.dp))
            Text("ABYSS-Ω", color = Color(0xFFFF6A3D), fontSize = 30.sp, fontWeight = FontWeight.Black, letterSpacing = 4.sp)
            Spacer(Modifier.height(10.dp))
            Text("当你凝视世界时，深渊也在凝视世界", color = Color.White, style = MaterialTheme.typography.titleMedium, textAlign = TextAlign.Center)
            Spacer(Modifier.height(12.dp))
            Text("上帝之眼 · 全球态势感知系统", color = Color(0xFFFFB199), style = MaterialTheme.typography.bodyMedium)
            Spacer(Modifier.height(8.dp))
            Text("NOTHING ESCAPES THE EYE.", color = Color(0xFFE5E7EB), fontWeight = FontWeight.Bold, letterSpacing = 2.sp)
            Spacer(Modifier.height(4.dp))
            Text("万物皆在注视之下。", color = Color(0xFF9CA3AF), style = MaterialTheme.typography.bodySmall)
        }
    }
}
