param(
    [string]$Keystore = "D:\GeoAgent-Release-Signing\geoagent-release.jks",
    [string]$Alias = "geoagent"
)
$ErrorActionPreference = "Stop"
if (-not (Test-Path -LiteralPath $Keystore -PathType Leaf)) { throw "Keystore not found: $Keystore" }
$secure = Read-Host "Enter the geoagent Keystore password (hidden)" -AsSecureString
$ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
try {
    $plain = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)
    $env:GEOAGENT_TEMP_STOREPASS = $plain
    $lines = & keytool -list -v -keystore $Keystore -alias $Alias '-storepass:env:GEOAGENT_TEMP_STOREPASS' 2>&1
    if ($LASTEXITCODE -ne 0) { throw "keytool could not read the Keystore. The password or alias may be wrong." }
    $lines | Where-Object { $_ -match 'Alias name:|Entry type:|SHA1:|SHA256:' }
}
finally {
    if ($ptr -ne [IntPtr]::Zero) { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
    $plain = $null
    Remove-Item Env:GEOAGENT_TEMP_STOREPASS -ErrorAction SilentlyContinue
}
