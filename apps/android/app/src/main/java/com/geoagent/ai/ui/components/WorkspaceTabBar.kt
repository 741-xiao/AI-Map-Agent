package com.geoagent.ai.ui.components

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.geoagent.ai.ui.navigation.WorkspaceDestination

@Composable
fun WorkspaceTabBar(
    selected: WorkspaceDestination,
    onSelected: (WorkspaceDestination) -> Unit,
    modifier: Modifier = Modifier
) {
    Surface(modifier = modifier.fillMaxWidth(), color = MaterialTheme.colorScheme.surface.copy(alpha = 0.96f)) {
        Row(
            modifier = Modifier.fillMaxWidth().padding(horizontal = 8.dp, vertical = 2.dp),
            horizontalArrangement = Arrangement.SpaceEvenly
        ) {
            WorkspaceDestination.entries.forEach { destination ->
                TextButton(onClick = { onSelected(destination) }) {
                    Text(if (destination == selected) "[${destination.label}]" else destination.label)
                }
            }
        }
    }
}
