package com.geoagent.ai

import android.app.Application
import com.amap.api.location.AMapLocationClient
import com.amap.api.maps.MapsInitializer
import com.amap.api.navi.AMapNavi
import org.maplibre.android.MapLibre

class GeoAgentApplication : Application() {
    override fun onCreate() {
        super.onCreate()
        MapLibre.getInstance(this)
        // AMap requires privacy compliance before map, location, search, or navigation setup.
        MapsInitializer.updatePrivacyShow(this, true, true)
        MapsInitializer.updatePrivacyAgree(this, true)
        AMapLocationClient.updatePrivacyShow(this, true, true)
        AMapLocationClient.updatePrivacyAgree(this, true)
        val configuredKey = getSharedPreferences("ai_map_agent", MODE_PRIVATE)
            .getString("amap_android_key", BuildConfig.AMAP_ANDROID_KEY)
            .orEmpty()
            .trim()
        if (configuredKey.isNotBlank()) {
            MapsInitializer.setApiKey(configuredKey)
            AMapNavi.setApiKey(this, configuredKey)
        }
    }
}
