param(
    [string]$Alias = "ai-map-agent-release",
    [string]$Validity = "10000"
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$android = Join-Path $root "apps\android"
$keystoreDir = Join-Path $android "keystore"
$keystore = Join-Path $keystoreDir "ai-map-agent-release.jks"
New-Item -ItemType Directory -Path $keystoreDir -Force | Out-Null
if (Test-Path $keystore) { throw "Release keystore already exists at $keystore" }
$storePassword = Read-Host "Enter release keystore password" -AsSecureString
$keyPassword = Read-Host "Enter release key password" -AsSecureString
function Convert-SecureStringToPlainText([Security.SecureString]$Value) {
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($Value)
    try { return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
}
$store = Convert-SecureStringToPlainText $storePassword
$key = Convert-SecureStringToPlainText $keyPassword
try {
    & keytool -genkeypair -v -keystore $keystore -storetype PKCS12 -alias $Alias -keyalg RSA -keysize 2048 -validity $Validity -storepass $store -keypass $key -dname "CN=AI Map Agent, OU=Mobile, O=GeoAgent, L=Unknown, ST=Unknown, C=CN"
    $props = @"
storeFile=$keystore
storePassword=$store
keyAlias=$Alias
keyPassword=$key
"@
    $props | Set-Content -LiteralPath (Join-Path $android 'keystore.properties') -Encoding UTF8
    Write-Output "Created release keystore: $keystore"
    Write-Output "Run apps/android/gradlew.bat signingReport to obtain the real release SHA1."
}
finally {
    $store = $null
    $key = $null
}
