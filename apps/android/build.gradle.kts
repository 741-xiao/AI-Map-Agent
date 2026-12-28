plugins {
    id("com.android.application") version "8.9.2" apply false
    id("org.jetbrains.kotlin.android") version "2.0.21" apply false
    id("org.jetbrains.kotlin.plugin.compose") version "2.0.21" apply false
}

// Gradle 8.x writes Windows test-worker classpaths as UTF-8 arg files, while
// the JVM reads them with the system encoding. A non-ASCII project path can
// therefore make test classes disappear at runtime with ClassNotFoundException.
// Keep generated build paths ASCII and allow CI or developers to override the
// location when needed.
val aiMapBuildRoot = providers.gradleProperty("aiMapBuildDir")
    .orElse(providers.environmentVariable("AI_MAP_BUILD_DIR"))
    .orElse("C:/AIMapAgentBuild")
    .get()

layout.buildDirectory = file(aiMapBuildRoot)
subprojects {
    layout.buildDirectory = rootProject.layout.buildDirectory.dir(name)
}
