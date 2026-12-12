param([string]$OverlaysRoot=(Join-Path (Split-Path (Split-Path $PSScriptRoot -Parent) -Parent) 'OBS Twitch alerts/OBS Twitch Overlays'))
$ErrorActionPreference='Stop'
$project=Split-Path $PSScriptRoot -Parent
$core=Join-Path $OverlaysRoot 'build_core/RelWithDebInfo/nexus-twitch-core.dll'
$expected='b63edcf710e7453f6ab0b82751d63fbd9316f687442fbe1d27c6a402e9775a3d'
if(!(Test-Path -LiteralPath $core) -or (Get-FileHash -LiteralPath $core).Hash.ToLowerInvariant() -ne $expected){throw 'Use the verified, unchanged Core 1.3.2 SDK and prebuilt client library.'}
if((Get-FileHash -LiteralPath (Join-Path $OverlaysRoot 'build_core/RelWithDebInfo/nexus-core-engine.lib')).Hash.ToLowerInvariant() -ne '1cf25ce365309da948b1e538cdf11eb31e6f9649518e63b25df24f678980de88'){throw 'Core 1.3.2 client library mismatch.'}
$version=(Get-Content (Join-Path $project 'VERSION') -Raw).Trim()
$chatBuild=Join-Path $project ('build/ticker-chat-'+$version)
$deps=Join-Path $OverlaysRoot '.deps'
$prefix=@($deps,(Join-Path $deps 'obs-deps-2025-07-11-x64'),(Join-Path $deps 'obs-deps-qt6-2025-07-11-x64')) -join ';'
& "$PSScriptRoot/Invoke-CMake.ps1" -S "$project/integrations/ticker-chat" -B "$chatBuild" -A x64 "-DOVERLAYS=$OverlaysRoot" "-DCMAKE_PREFIX_PATH=$prefix" "-Dlibobs_DIR=$deps/cmake"
if($LASTEXITCODE -ne 0){throw 'Chat configuration failed.'}
& "$PSScriptRoot/Invoke-CMake.ps1" --build "$chatBuild" --config RelWithDebInfo --parallel 3
if($LASTEXITCODE -ne 0){throw 'Chat build failed.'}
# Separate PDBs per release: OBS may keep the preceding release's symbols open.
New-Item -ItemType Directory -Force "$project/build/ticker-chat/RelWithDebInfo" | Out-Null
Copy-Item -LiteralPath "$chatBuild/RelWithDebInfo/nexus-ticker-chat.dll" -Destination "$project/build/ticker-chat/RelWithDebInfo/nexus-ticker-chat.dll" -Force
Copy-Item -LiteralPath $core -Destination "$project/build/ticker-chat/core132.dll" -Force
Copy-Item -LiteralPath "$OverlaysRoot/integration/twitch-core/core/shared/core-contract.json" -Destination "$project/build/ticker-chat/core-contract.json" -Force
Write-Output 'Built ticker chat; Core 1.3.2 copied unchanged. Run scripts/build.py next.'
