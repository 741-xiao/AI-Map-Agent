package com.geoagent.ai

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class GeoCoordinateTest {
    @Test fun outsideChinaIsUnchanged() {
        val point = GeoCoordinate.wgs84ToGcj02(-122.4194, 37.7749)
        assertEquals(-122.4194, point.first, 0.0000001)
        assertEquals(37.7749, point.second, 0.0000001)
    }

    @Test fun BeijingWgs84UsesOneGcj02Transform() {
        val wgs84Longitude = 116.397128
        val wgs84Latitude = 39.916527
        val point = GeoCoordinate.wgs84ToGcj02(wgs84Longitude, wgs84Latitude)
        assertEquals(116.403372494, point.first, 0.000001)
        assertEquals(39.917930749, point.second, 0.000001)
        assertTrue(kotlin.math.abs(point.first - wgs84Longitude) > 0.001)
        assertTrue(kotlin.math.abs(point.second - wgs84Latitude) > 0.001)
    }
}
