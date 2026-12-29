$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$target = Join-Path $root 'references/upstream'
New-Item -ItemType Directory -Force $target | Out-Null
$sources = [ordered]@{
  maplibre_native = 'https://github.com/maplibre/maplibre-native.git'
  maplibre_compose = 'https://github.com/maplibre/maplibre-compose.git'
  organicmaps = 'https://github.com/organicmaps/organicmaps.git'
  comaps = 'https://github.com/comaps/comaps.git'
  openfreemap = 'https://github.com/hyperknot/openfreemap.git'
  pelias_api = 'https://github.com/pelias/api.git'
  or_tools = 'https://github.com/google/or-tools.git'
  openai_agents_python = 'https://github.com/openai/openai-agents-python.git'
  modelcontextprotocol_python_sdk = 'https://github.com/modelcontextprotocol/python-sdk.git'
  compose_samples = 'https://github.com/android/compose-samples.git'
  worldmonitor = 'https://github.com/koala73/worldmonitor.git'
}
foreach($entry in $sources.GetEnumerator()) {
  $destination = Join-Path $target $entry.Key
  if(Test-Path (Join-Path $destination '.git')) { Write-Host "already $($entry.Key)"; continue }
  Write-Host "cloning $($entry.Key)"
  git clone --filter=blob:none --depth 1 --no-checkout $entry.Value $destination
  git -C $destination checkout --quiet
}
Write-Host "downloaded open source integration references"
