$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$android = Join-Path $root "apps\android"
$keystore = "D:\GeoAgent-Release-Signing\geoagent-release.jks"
if (-not (Test-Path -LiteralPath $keystore -PathType Leaf)) { throw "Keystore not found: $keystore" }
function Convert-SecureStringToPlainText([Security.SecureString]$Value) {
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($Value)
    try { return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
}
$storeSecure = Read-Host "Enter release Keystore password (hidden)" -AsSecureString
$keySecure = Read-Host "Enter geoagent key password (hidden)" -AsSecureString
$store = Convert-SecureStringToPlainText $storeSecure
$key = Convert-SecureStringToPlainText $keySecure
$env:GEOAGENT_RELEASE_KEYSTORE = $keystore
$env:GEOAGENT_RELEASE_KEY_ALIAS = "geoagent"
$env:GEOAGENT_RELEASE_STORE_PASSWORD = $store
$env:GEOAGENT_RELEASE_KEY_PASSWORD = $key
try {
    Push-Location $android
    try {
        & .\gradlew.bat --no-daemon signingReport
        if ($LASTEXITCODE -ne 0) { throw "signingReport failed" }
        & .\gradlew.bat --no-daemon assembleRelease
        if ($LASTEXITCODE -ne 0) { throw "assembleRelease failed" }
    }
    finally { Pop-Location }
    $buildRoot = if ($env:AI_MAP_BUILD_DIR) { $env:AI_MAP_BUILD_DIR } else { "C:\AIMapAgentBuild" }
    Write-Output "Signed release APK: $(Join-Path $buildRoot 'app\outputs\apk\release\app-release.apk')"
}
finally {
    $store = $null
    $key = $null
    Remove-Item Env:GEOAGENT_RELEASE_KEYSTORE -ErrorAction SilentlyContinue
    Remove-Item Env:GEOAGENT_RELEASE_KEY_ALIAS -ErrorAction SilentlyContinue
    Remove-Item Env:GEOAGENT_RELEASE_STORE_PASSWORD -ErrorAction SilentlyContinue
    Remove-Item Env:GEOAGENT_RELEASE_KEY_PASSWORD -ErrorAction SilentlyContinue
}
