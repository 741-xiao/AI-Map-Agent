package com.geoagent.ai

import org.maplibre.android.MapLibre
import android.app.Application

class GeoAgentApplication : Application() {
    override fun onCreate() {
        super.onCreate()
        MapLibre.getInstance(this)
        OfflineMapPackManager(this).seedBundledTiles()
    }
}
