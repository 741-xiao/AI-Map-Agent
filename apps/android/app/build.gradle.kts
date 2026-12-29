plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
}
import java.util.Properties
import org.jetbrains.kotlin.gradle.dsl.JvmTarget

val keystoreProperties = Properties()
val keystorePropertiesFile = rootProject.file("keystore.properties")
if (keystorePropertiesFile.exists()) keystorePropertiesFile.inputStream().use(keystoreProperties::load)
val releaseKeystorePath = System.getenv("GEOAGENT_RELEASE_KEYSTORE")
    ?: "D:/GeoAgent-Release-Signing/geoagent-release.jks"
val releaseStorePassword = System.getenv("GEOAGENT_RELEASE_STORE_PASSWORD")
val releaseKeyPassword = System.getenv("GEOAGENT_RELEASE_KEY_PASSWORD")
val releaseKeyAlias = System.getenv("GEOAGENT_RELEASE_KEY_ALIAS") ?: "geoagent"
val releaseSigningAvailable = File(releaseKeystorePath).exists() &&
    !releaseStorePassword.isNullOrBlank() && !releaseKeyPassword.isNullOrBlank()
val apiBaseUrl = System.getenv("AI_MAP_API_BASE_URL") ?: "https://ai-map-agent.onrender.com"
android {
    namespace = "com.geoagent.ai"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.geoagent.ai"
        minSdk = 26
        targetSdk = 35
        versionCode = 5
        versionName = "0.5.0"

        buildConfigField("String", "API_BASE_URL", "\"${apiBaseUrl.replace("\\", "\\\\").replace("\"", "\\\"")}\"")
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
        vectorDrawables { useSupportLibrary = true }
        ndk { abiFilters += setOf("armeabi-v7a", "arm64-v8a") }
    }

    signingConfigs {
        if (keystorePropertiesFile.exists()) {
            create("release") {
                storeFile = file(keystoreProperties["storeFile"] as String)
                storePassword = keystoreProperties["storePassword"] as String
                keyAlias = keystoreProperties["keyAlias"] as String
                keyPassword = keystoreProperties["keyPassword"] as String
            }
        } else if (releaseSigningAvailable) {
            create("release") {
                storeFile = file(releaseKeystorePath)
                storePassword = releaseStorePassword
                keyAlias = releaseKeyAlias
                keyPassword = releaseKeyPassword
            }
        }
    }

    buildTypes {
        debug {
            isMinifyEnabled = false
        }
        release {
            if (keystorePropertiesFile.exists() || releaseSigningAvailable) {
                signingConfig = signingConfigs.getByName("release")
            }
            isMinifyEnabled = false
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro"
            )
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlin { compilerOptions { jvmTarget.set(JvmTarget.JVM_17) } }
    buildFeatures {
        compose = true
        buildConfig = true
    }
    packaging {
        resources.excludes += "/META-INF/{AL2.0,LGPL2.1}"
    }
}

dependencies {
    val composeBom = platform("androidx.compose:compose-bom:2024.09.03")
    implementation(composeBom)
    androidTestImplementation(composeBom)

    implementation("androidx.core:core-ktx:1.13.1")
    implementation("androidx.activity:activity-compose:1.9.2")
    implementation("androidx.lifecycle:lifecycle-runtime-compose:2.8.6")
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.ui:ui-tooling-preview")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.compose.material:material-icons-extended")
    implementation("androidx.lifecycle:lifecycle-viewmodel-compose:2.8.6")
    implementation("org.maplibre.gl:android-sdk:13.7.1")
    implementation("org.maplibre.navigation:navigation-core:5.0.0-pre13") {
        exclude(group = "org.maplibre.gl", module = "geojson")
        exclude(group = "org.maplibre.gl", module = "turf")
    }
    // Open navigation engine backed by the OpenStreetMap route contract.
    debugImplementation("androidx.compose.ui:ui-tooling")

    testImplementation("junit:junit:4.13.2")
    androidTestImplementation("androidx.test.ext:junit:1.2.1")
    androidTestImplementation("androidx.test.espresso:espresso-core:3.6.1")
    androidTestImplementation("androidx.compose.ui:ui-test-junit4")
}




