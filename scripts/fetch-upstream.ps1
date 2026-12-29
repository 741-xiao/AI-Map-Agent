$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$target = Join-Path $root 'references/upstream'
New-Item -ItemType Directory -Force $target | Out-Null

$sources = [ordered]@{
    travel_agent = 'https://github.com/Tripya/travel_agent.git'
    droidagent = 'https://github.com/york1996/DroidAgent.git'
    amap_mcp_server = 'https://github.com/sugarforever/amap-mcp-server.git'
    map_mcp = 'https://github.com/dkedar7/map-mcp.git'
    maplibre_navigation_android = 'https://github.com/maplibre/maplibre-navigation-android.git'
    amap_agent_skills = 'https://github.com/AMap-Web/amap-map-agent-skills.git'
    osrm_backend = 'https://github.com/Project-OSRM/osrm-backend.git'
    valhalla = 'https://github.com/valhalla/valhalla.git'
    nominatim = 'https://github.com/osm-search/Nominatim.git'
    overpass_api = 'https://github.com/drolbr/Overpass-API.git'
    graphhopper = 'https://github.com/graphhopper/graphhopper.git'
}

foreach ($entry in $sources.GetEnumerator()) {
    $destination = Join-Path $target $entry.Key
    if (Test-Path (Join-Path $destination '.git')) {
        git -C $destination fetch --depth 1 origin
        git -C $destination reset --hard origin/HEAD
    } else {
        git clone --depth 1 $entry.Value $destination
    }
}

Write-Host "Upstream sources refreshed under $target"
