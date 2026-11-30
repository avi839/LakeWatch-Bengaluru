# Builds the slim API bundle for Embarko into $env:TEMP\lakewatch-api and packs it as lakewatch-api.tar.gz.
# Needs the pipeline outputs (data/processed, data/interim/classes) and the project .venv.
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$out = Join-Path $env:TEMP "lakewatch-api"
if (Test-Path $out) { Remove-Item -Recurse -Force $out }
New-Item -ItemType Directory -Force "$out\lakewatch\api", "$out\data\processed", "$out\data\interim\layers", "$out\outputs" | Out-Null

Copy-Item "$PSScriptRoot\api\*" $out -Recurse
Copy-Item "$root\src\lakewatch\__init__.py" "$out\lakewatch\"
Copy-Item "$root\src\lakewatch\api\__init__.py", "$root\src\lakewatch\api\main.py" "$out\lakewatch\api\"
Get-ChildItem "$root\data\processed" -File | Where-Object Name -ne ".gitkeep" | Copy-Item -Destination "$out\data\processed"
Copy-Item "$root\outputs\figures" "$out\outputs\figures" -Recurse

& "$root\.venv\Scripts\python.exe" "$PSScriptRoot\render_layers.py" "$root\data\interim" "$out\data\interim\layers"
if ($LASTEXITCODE -ne 0) { throw "layer rendering failed" }

$tgz = Join-Path $env:TEMP "lakewatch-api.tar.gz"
tar.exe -czf $tgz --exclude=__pycache__ -C $out .
"{0} ({1:N1} MB)" -f $tgz, ((Get-Item $tgz).Length / 1MB)
