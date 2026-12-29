package com.geoagent.ai

import android.content.Context
import org.maplibre.android.geometry.LatLng
import org.maplibre.android.geometry.LatLngBounds
import org.maplibre.android.offline.OfflineManager
import org.maplibre.android.offline.OfflineRegion
import org.maplibre.android.offline.OfflineRegionStatus
import org.maplibre.android.offline.OfflineTilePyramidRegionDefinition
import java.util.zip.ZipInputStream

internal data class OfflinePackProgress(
    val id: String,
    val state: String,
    val completedBytes: Long = 0,
    val totalBytes: Long = 0,
    val completedTiles: Long = 0,
    val totalTiles: Long = 0,
    val error: String? = null
)

internal class OfflineMapPackManager(context: Context) {
    private val appContext = context.applicationContext
    private val manager = OfflineManager.getInstance(appContext)

    fun seedBundledTiles() {
        Thread {
            runCatching {
                appContext.assets.open("offline_tiles.zip").use { input ->
                    ZipInputStream(input).use { zip ->
                        var entry = zip.nextEntry
                        while (entry != null) {
                            if (!entry.isDirectory && entry.name.endsWith(".png")) {
                                val parts = entry.name.removeSuffix(".png").split('/')
                                if (parts.size == 3) {
                                    val url = "https://tile.openstreetmap.de/${parts[0]}/${parts[1]}/${parts[2]}.png"
                                    manager.putResourceWithUrl(url, zip.readBytes(), System.currentTimeMillis(), 0L, "bundled", false)
                                }
                            }
                            zip.closeEntry()
                            entry = zip.nextEntry
                        }
                    }
                }
            }
        }.start()
    }

    fun setCacheLimit(bytes: Long = 600_000_000L) {
        manager.setMaximumAmbientCacheSize(bytes, object : OfflineManager.FileSourceCallback {
            override fun onSuccess() = Unit
            override fun onError(message: String) = Unit
        })
    }

    fun downloadChinaOverview(callback: (OfflinePackProgress) -> Unit) {
        createRegion(
            id = "china-overview",
            bounds = LatLngBounds.Builder()
                .include(LatLng(53.6, 73.5))
                .include(LatLng(18.1, 134.8))
                .build(),
            minZoom = 2.0,
            maxZoom = 8.0,
            callback = callback
        )
    }

    fun downloadGlobalOverview(callback: (OfflinePackProgress) -> Unit) {
        createRegion(
            id = "global-overview",
            bounds = LatLngBounds.Builder()
                .include(LatLng(85.0, -180.0))
                .include(LatLng(-60.0, 180.0))
                .build(),
            minZoom = 0.0,
            maxZoom = 4.0,
            callback = callback
        )
    }

    fun list(callback: (List<OfflinePackProgress>) -> Unit) {
        manager.listOfflineRegions(object : OfflineManager.ListOfflineRegionsCallback {
            override fun onList(regions: Array<OfflineRegion>?) {
                val safeRegions = regions.orEmpty()
                safeRegions.forEach { region ->
                    region.getStatus(object : OfflineRegion.OfflineRegionStatusCallback {
                        override fun onStatus(status: OfflineRegionStatus?) {
                            if (status != null) callback(listOf(status.toProgress(region)))
                        }
                        override fun onError(message: String?) = callback(listOf(OfflinePackProgress(region.id.toString(), "error", error = message)))
                    })
                }
                if (safeRegions.isEmpty()) callback(emptyList())
            }
            override fun onError(message: String) = callback(listOf(OfflinePackProgress("offline", "error", error = message)))
        })
    }

    fun delete(id: Long, callback: (Boolean, String?) -> Unit) {
        manager.getOfflineRegion(id, object : OfflineManager.GetOfflineRegionCallback {
            override fun onRegion(region: OfflineRegion) {
                region.delete(object : OfflineRegion.OfflineRegionDeleteCallback {
                    override fun onDelete() = callback(true, null)
                    override fun onError(message: String) = callback(false, message)
                })
            }
            override fun onRegionNotFound() = callback(false, "region not found")
            override fun onError(message: String) = callback(false, message)
        })
    }

    private fun createRegion(id: String, bounds: LatLngBounds, minZoom: Double, maxZoom: Double, callback: (OfflinePackProgress) -> Unit) {
        setCacheLimit()
        val definition = OfflineTilePyramidRegionDefinition(OPEN_MAP_STYLE_URL, bounds, minZoom, maxZoom, 1f)
        manager.createOfflineRegion(definition, id.toByteArray(), object : OfflineManager.CreateOfflineRegionCallback {
            override fun onCreate(region: OfflineRegion) {
                region.setObserver(object : OfflineRegion.OfflineRegionObserver {
                    override fun onStatusChanged(status: OfflineRegionStatus) = callback(status.toProgress(region))
                    override fun onError(error: org.maplibre.android.offline.OfflineRegionError) = callback(OfflinePackProgress(id, "error", error = error.message))
                    override fun mapboxTileCountLimitExceeded(limit: Long) = callback(OfflinePackProgress(id, "error", error = "tile limit $limit"))
                })
                region.setDownloadState(OfflineRegion.STATE_ACTIVE)
                callback(OfflinePackProgress(id, "downloading"))
            }
            override fun onError(message: String) = callback(OfflinePackProgress(id, "error", error = message))
        })
    }

    private fun OfflineRegionStatus.toProgress(region: OfflineRegion) = OfflinePackProgress(
        id = region.id.toString(),
        state = if (isComplete) "complete" else "downloading",
        completedBytes = completedTileSize,
        totalBytes = requiredResourceCount,
        completedTiles = completedTileCount,
        totalTiles = requiredResourceCount
    )

    private companion object { const val OPEN_MAP_STYLE_URL = "https://tiles.openfreemap.org/styles/bright" }
}
