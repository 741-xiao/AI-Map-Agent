package com.geoagent.ai

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject
import org.maplibre.navigation.core.navigation.AndroidMapLibreNavigation
import org.maplibre.navigation.core.navigation.MapLibreNavigationOptions
import org.maplibre.navigation.core.routeprogress.ProgressChangeListener

/** Owns one MapLibre turn-by-turn session and exposes only stable app-level state. */
internal class MapLibreNavigationController(context: Context) {
    private val navigation = AndroidMapLibreNavigation(
        context = context.applicationContext,
        options = MapLibreNavigationOptions(
            defaultMilestonesEnabled = false,
            enableOffRouteDetection = true,
            enableFasterRouteDetection = false,
            manuallyEndNavigationUponCompletion = false,
        ),
    )

    var state: State = State.Idle
        private set

    init {
        navigation.addProgressChangeListener(ProgressChangeListener { _, progress ->
            state = State.Running(
                distanceRemainingMeters = progress.distanceRemaining,
                durationRemainingSeconds = progress.durationRemaining,
                fraction = progress.fractionTraveled,
            )
        })
    }

    fun start(route: List<RoutePoint>, distanceMeters: Int?, durationSeconds: Int?, mode: String = "driving"): Result<Unit> = runCatching {
        require(route.size >= 2) { "MapLibre navigation requires at least two route points" }
        val geometry = encodePolyline(route)
        val distance = distanceMeters?.toDouble() ?: 0.0
        val duration = durationSeconds?.toDouble() ?: 0.0
        val first = route.first()
        val step = JSONObject()
            .put("geometry", geometry)
            .put("distance", distance)
            .put("duration", duration)
            .put("mode", mode)
            .put("maneuver", JSONObject()
                .put("location", JSONArray().put(first.longitude).put(first.latitude))
                .put("bearing_before", 0.0)
                .put("bearing_after", 0.0)
                .put("type", "depart")
                .put("instruction", "开始导航"))
        val routeJson = JSONObject()
            .put("geometry", geometry)
            .put("distance", distance)
            .put("duration", duration)
            .put("legs", JSONArray().put(JSONObject()
                .put("distance", distance)
                .put("duration", duration)
                .put("steps", JSONArray().put(step))))
        navigation.startNavigation(org.maplibre.navigation.core.models.DirectionsRoute.fromJson(routeJson.toString()))
        state = State.Running(distance, duration, 0f)
    }.onFailure { state = State.Error(it.message ?: "MapLibre navigation failed") }

    fun stop() {
        navigation.stopNavigation()
        state = State.Idle
    }

    fun destroy() {
        navigation.onDestroy()
        state = State.Idle
    }

    sealed interface State {
        data object Idle : State
        data class Running(val distanceRemainingMeters: Double, val durationRemainingSeconds: Double, val fraction: Float) : State
        data class Error(val message: String) : State
    }

    private fun encodePolyline(points: List<RoutePoint>): String {
        var lastLatitude = 0
        var lastLongitude = 0
        return buildString {
            points.forEach { point ->
                val latitude = (point.latitude * 1e5).roundToIntCompat()
                val longitude = (point.longitude * 1e5).roundToIntCompat()
                append(encodeDelta(latitude - lastLatitude))
                append(encodeDelta(longitude - lastLongitude))
                lastLatitude = latitude
                lastLongitude = longitude
            }
        }
    }

    private fun encodeDelta(value: Int): String {
        var current = if (value < 0) (value shl 1).inv() else value shl 1
        return buildString {
            while (current >= 0x20) {
                append((((current and 0x1f) or 0x20) + 63).toChar())
                current = current ushr 5
            }
            append((current + 63).toChar())
        }
    }

    private fun Double.roundToIntCompat(): Int = kotlin.math.round(this).toInt()
}
