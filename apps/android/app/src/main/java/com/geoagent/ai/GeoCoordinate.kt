package com.geoagent.ai

import kotlin.math.cos
import kotlin.math.sin

object GeoCoordinate {
    private const val PI = 3.14159265358979323846
    private const val A = 6378245.0
    private const val EE = 0.00669342162296594323

    fun wgs84ToGcj02(longitude: Double, latitude: Double): Pair<Double, Double> {
        if (outOfChina(longitude, latitude)) return longitude to latitude
        val dLat = transformLat(longitude - 105.0, latitude - 35.0)
        val dLon = transformLon(longitude - 105.0, latitude - 35.0)
        val radLat = latitude / 180.0 * PI
        var magic = sin(radLat)
        magic = 1 - EE * magic * magic
        val sqrtMagic = kotlin.math.sqrt(magic)
        val mgLat = latitude + (dLat * 180.0) / ((A * (1 - EE)) / (magic * sqrtMagic) * PI)
        val mgLon = longitude + (dLon * 180.0) / (A / sqrtMagic * cos(radLat) * PI)
        return mgLon to mgLat
    }

    private fun outOfChina(longitude: Double, latitude: Double): Boolean = longitude !in 72.004..137.8347 || latitude !in 0.8293..55.8271
    private fun transformLat(x: Double, y: Double): Double = -100 + 2 * x + 3 * y + 0.2 * y * y + 0.1 * x * y + 0.2 * kotlin.math.sqrt(kotlin.math.abs(x)) + (20 * sin(6 * x * PI) + 20 * sin(2 * x * PI)) * 2 / 3 + (20 * sin(y * PI) + 40 * sin(y / 3 * PI)) * 2 / 3 + (160 * sin(y / 12 * PI) + 320 * sin(y * PI / 30)) * 2 / 3
    private fun transformLon(x: Double, y: Double): Double = 300 + x + 2 * y + 0.1 * x * x + 0.1 * x * y + 0.1 * kotlin.math.sqrt(kotlin.math.abs(x)) + (20 * sin(6 * x * PI) + 20 * sin(2 * x * PI)) * 2 / 3 + (20 * sin(x * PI) + 40 * sin(x / 3 * PI)) * 2 / 3 + (150 * sin(x / 12 * PI) + 300 * sin(x / 30 * PI)) * 2 / 3
}
