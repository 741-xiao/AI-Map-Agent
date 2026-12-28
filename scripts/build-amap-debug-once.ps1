param(
    [string]$AmapKeyFile,
    [string]$ApiBaseUrl
)
$ErrorActionPreference = "Stop"
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot ".." )).Path
$androidRoot = Join-Path $projectRoot "apps\android"
$key = $null
$previousKey = [Environment]::GetEnvironmentVariable("AMAP_ANDROID_KEY", "Process")
$previousApiBaseUrl = [Environment]::GetEnvironmentVariable("AI_MAP_API_BASE_URL", "Process")
try {
    if ($AmapKeyFile) {
        $keyPath = [IO.Path]::GetFullPath((Resolve-Path -LiteralPath $AmapKeyFile).Path)
        $projectPrefix = $projectRoot.TrimEnd([IO.Path]::DirectorySeparatorChar, [IO.Path]::AltDirectorySeparatorChar) + [IO.Path]::DirectorySeparatorChar
        if ($keyPath.StartsWith($projectPrefix, [StringComparison]::OrdinalIgnoreCase)) {
            throw "The AMap Key file must be outside the shared project directory."
        }
        $key = (Get-Content -LiteralPath $keyPath -Raw).Trim()
    } else {
        $key = [Environment]::GetEnvironmentVariable("AMAP_ANDROID_KEY", "Process")
    }
    if (-not [String]::IsNullOrWhiteSpace($key)) {
        if ($key -match '\s') { throw "The AMap Key source contains whitespace." }
        [Environment]::SetEnvironmentVariable("AMAP_ANDROID_KEY", $key, "Process")
    } else {
        [Environment]::SetEnvironmentVariable("AMAP_ANDROID_KEY", $null, "Process")
    }
    if ($ApiBaseUrl) {
        $parsedApiBaseUrl = $null
        if (-not [Uri]::TryCreate($ApiBaseUrl.TrimEnd('/'), [UriKind]::Absolute, [ref]$parsedApiBaseUrl) -or
            $parsedApiBaseUrl.Scheme -notin @('http', 'https') -or
            [String]::IsNullOrWhiteSpace($parsedApiBaseUrl.Host) -or
            -not [String]::IsNullOrWhiteSpace($parsedApiBaseUrl.UserInfo)) {
            throw "ApiBaseUrl must be an absolute http(s) URL without embedded credentials."
        }
        [Environment]::SetEnvironmentVariable("AI_MAP_API_BASE_URL", $ApiBaseUrl.TrimEnd('/'), "Process")
    }
    Push-Location $androidRoot
    try {
        & .\gradlew.bat --no-daemon assembleDebug
        if ($LASTEXITCODE -ne 0) { throw "assembleDebug failed" }
    }
    finally { Pop-Location }
    $buildRoot = if ($env:AI_MAP_BUILD_DIR) { $env:AI_MAP_BUILD_DIR } else { "C:\AIMapAgentBuild" }
    Write-Output "Debug APK built: $(Join-Path $buildRoot 'app\outputs\apk\debug\app-debug.apk')"
}
finally {
    $key = $null
    if ($null -eq $previousKey) {
        [Environment]::SetEnvironmentVariable("AMAP_ANDROID_KEY", $null, "Process")
    } else {
        [Environment]::SetEnvironmentVariable("AMAP_ANDROID_KEY", $previousKey, "Process")
    }
    if ($null -eq $previousApiBaseUrl) {
        [Environment]::SetEnvironmentVariable("AI_MAP_API_BASE_URL", $null, "Process")
    } else {
        [Environment]::SetEnvironmentVariable("AI_MAP_API_BASE_URL", $previousApiBaseUrl, "Process")
    }
}
