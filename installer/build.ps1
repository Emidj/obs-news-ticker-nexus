$ErrorActionPreference='Stop'
$project = Split-Path $PSScriptRoot -Parent
$version=(Get-Content (Join-Path $project 'VERSION') -Raw).Trim()
if($version -notmatch '^\d+\.\d+\.\d+$'){throw 'Invalid release version'}
Push-Location $project
try {
    $files = [ordered]@{
        plugin='build/obs-news-ticker-nexus.dll'
        core='build/ticker-chat/core132.dll'
        'chat-bridge'='build/ticker-chat/RelWithDebInfo/nexus-ticker-chat.dll'
        'chat-effect'='data/effects/signature-chat.effect'
        'chat-guide'='docs/signature-chat.md'
        'release-120'='docs/RELEASE-1.2.0.md'
        'release-121'='docs/RELEASE-1.2.1.md'
        'release-122'='docs/RELEASE-1.2.2.md'
        'release-123'='docs/RELEASE-1.2.3.md'
        'release-124'='docs/RELEASE-1.2.4.md'
        'release-125'='docs/RELEASE-1.2.5.md'
        es='data/locale/es-ES.ini'
        en='data/locale/en-US.ini'
        it='data/locale/it-IT.ini'
        fr='data/locale/fr-FR.ini'
        de='data/locale/de-DE.ini'
        'installer-locale'='installer/strings.json'
        branding='installer/branding/nexus-sidebar.png'
        'app-icon'='installer/branding/nexus.ico'
        effect='data/effects/ticker-fade.effect'
        'signature-effect'='data/effects/signature.effect'
        'signature-guide'='docs/signature-native-integration.md'
        'release-110'='docs/RELEASE-1.1.0.md'
        'release-111'='docs/RELEASE-1.1.1.md'
        'release-112'='docs/RELEASE-1.1.2.md'
        'release-113'='docs/RELEASE-1.1.3.md'
        'release-114'='docs/RELEASE-1.1.4.md'
        'weather-cities-provenance'='data/weather-cities-provenance.json'
        'map-artwork'='data/graphics/broadcast-reference.png'
        'design-artwork'='data/graphics/broadcast-designs.png'
        'compact-artwork'='data/graphics/compact-reference.png'
        'graphics-guide'='data/graphics/README.md'
        readme='README.md'
        'core-guide'='docs/twitch-core.md'
        'broadcast-guide'='docs/broadcast-reference.md'
        'now-playing-guide'='docs/now-playing-setup.md'
        'weather-guide'='docs/weather.md'
        'hype-guide'='docs/hype-train.md'
        'json-guide'='docs/now-playing-json-v1.md'
        'release-guide'='docs/RELEASE-1.0.0.md'
        'core-provenance'='core/PROVENANCE.md'
        'weather-capitals'='data/weather-capitals.json'
        license='LICENSE'
        'core-contract'='build/ticker-chat/core-contract.json'
        'ticker-contract'='shared/ticker-contract.json'
    }
    $extra = [ordered]@{
        'obs-plugins/64bit/nexus-ticker-chat.dll'='chat-bridge'
        'data/obs-plugins/obs-news-ticker-nexus/docs/signature-chat.md'='chat-guide'
        'data/obs-plugins/obs-news-ticker-nexus/docs/RELEASE-1.2.0.md'='release-120'
        'data/obs-plugins/obs-news-ticker-nexus/docs/RELEASE-1.2.1.md'='release-121'
        'data/obs-plugins/obs-news-ticker-nexus/docs/RELEASE-1.2.2.md'='release-122'
        'data/obs-plugins/obs-news-ticker-nexus/docs/RELEASE-1.2.3.md'='release-123'
        'data/obs-plugins/obs-news-ticker-nexus/docs/RELEASE-1.2.4.md'='release-124'
        'data/obs-plugins/obs-news-ticker-nexus/docs/RELEASE-1.2.5.md'='release-125'
        'data/obs-plugins/obs-news-ticker-nexus/effects/signature-chat.effect'='chat-effect'
        'data/obs-plugins/obs-news-ticker-nexus/effects/signature.effect'='signature-effect'
        'data/obs-plugins/obs-news-ticker-nexus/docs/signature-native-integration.md'='signature-guide'
        'data/obs-plugins/obs-news-ticker-nexus/docs/RELEASE-1.1.0.md'='release-110'
        'data/obs-plugins/obs-news-ticker-nexus/docs/RELEASE-1.1.1.md'='release-111'
        'data/obs-plugins/obs-news-ticker-nexus/docs/RELEASE-1.1.2.md'='release-112'
        'data/obs-plugins/obs-news-ticker-nexus/docs/RELEASE-1.1.3.md'='release-113'
        'data/obs-plugins/obs-news-ticker-nexus/docs/RELEASE-1.1.4.md'='release-114'
        'data/obs-plugins/obs-news-ticker-nexus/weather-cities-provenance.json'='weather-cities-provenance'
    }
    $index=0
    foreach($asset in (Get-ChildItem -LiteralPath 'data/graphics/signature' -Recurse -File -Filter '*.png' | Sort-Object FullName)) {
        $relative=$asset.FullName.Substring((Join-Path $project 'data').Length+1).Replace('\','/')
        $key='signature-asset-'+$index; $index++
        $files[$key]=$asset.FullName
        $extra['data/obs-plugins/obs-news-ticker-nexus/'+$relative]=$key
    }
    if($index -lt 66){throw 'Signature runtime assets missing; build the plugin first.'}
    foreach($asset in (Get-ChildItem -LiteralPath 'data/graphics/signature-chat' -Recurse -File -Filter '*.png' | Sort-Object FullName)){
        $relative=$asset.FullName.Substring((Join-Path $project 'data').Length+1).Replace('\','/')
        $key='chat-asset-'+$index;$index++;$files[$key]=$asset.FullName;$extra['data/obs-plugins/obs-news-ticker-nexus/'+$relative]=$key
    }
    if ((Get-FileHash $files.core).Hash.ToLowerInvariant() -ne 'b63edcf710e7453f6ab0b82751d63fbd9316f687442fbe1d27c6a402e9775a3d'){throw 'Core 1.3.2 hash mismatch'}
    if ((Get-Item $files.core).VersionInfo.ProductVersion -ne '1.3.2') { throw 'Core no compilado o versiÃ³n incorrecta.' }
    if((Get-Item $files['chat-bridge']).VersionInfo.ProductVersion -ne $version){throw 'Build the matching chat companion first.'}
    $previous = (Get-Content shared/known-previous-core.json -Raw | ConvertFrom-Json).SHA256
    $previousTicker = (Get-Content shared/known-previous-core.json -Raw | ConvertFrom-Json).Ticker120SHA256
    $previousHype = (Get-Content shared/known-previous-core.json -Raw | ConvertFrom-Json).Hype130SHA256
    $hashes = foreach ($name in $files.Keys) {
        $hash = (Get-FileHash -LiteralPath $files[$name]).Hash.ToLowerInvariant()
        '{"'+$name+'","'+$hash+'"}'
    }
    $extraRows=foreach($name in $extra.Keys){'{"'+$name+'","'+$extra[$name]+'"}'}
    $metadata = 'using System.Collections.Generic; internal static class Payload { public const string Version="'+$version+'",PreviousCoreHash="'+$previous+'",PreviousTickerCoreHash="'+$previousTicker+'",PreviousHypeCoreHash="'+$previousHype+'",PreviousStableCoreHash="4bf727eebd4bd8f48d8ab6d7eb40c44844291bd20d9105a3bd36b927c1f6178b"; public static readonly Dictionary<string,string> Hashes=new Dictionary<string,string>{'+($hashes -join ',')+'}; public static readonly Dictionary<string,string> ExtraFiles=new Dictionary<string,string>{'+($extraRows -join ',')+'}; }'
    [IO.File]::WriteAllText((Join-Path $project 'build/InstallerPayload.cs'),$metadata,(New-Object Text.UTF8Encoding($false)))
    New-Item -ItemType Directory -Force dist | Out-Null
    $destination = Join-Path $project ("dist/OBS-News-Ticker-NEXUS-"+$version+"-Windows-x64-Setup.exe")
    $appManifest=(Get-Content installer/app.manifest -Raw).Replace('version="1.0.0.0"',('version="'+$version+'.0"'))
    [IO.File]::WriteAllText((Join-Path $project 'build/installer.manifest'),$appManifest)
    $arguments = @('/nologo','/target:winexe','/platform:x64','/optimize+','/win32icon:installer/branding/nexus.ico','/win32manifest:build/installer.manifest',"/out:$destination",'/reference:System.Windows.Forms.dll','/reference:System.Drawing.dll','/reference:System.Web.Extensions.dll','/reference:System.Core.dll')
    foreach ($name in $files.Keys) { $arguments += '/resource:'+($files[$name])+','+$name }
    $arguments += @((Join-Path $project 'installer\Setup.cs'),(Join-Path $project 'installer\I18n.cs'),(Join-Path $project 'build\InstallerPayload.cs'))
    $response=Join-Path $project 'build/installer.rsp'
    [IO.File]::WriteAllLines($response,@($arguments | ForEach-Object {'"'+$_+'"'}),(New-Object Text.UTF8Encoding($true)))
    & 'C:/Windows/Microsoft.NET/Framework64/v4.0.30319/csc.exe' ('@'+$response)
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo compilar el instalador.' }
    $testManifest = $appManifest.Replace('requireAdministrator','asInvoker')
    [IO.File]::WriteAllText((Join-Path $project 'build/installer-test.manifest'),$testManifest)
    $testArguments = $arguments | ForEach-Object {
        if ($_ -eq "/out:$destination") { '/out:'+(Join-Path $project 'build/installer-test.exe') }
        elseif ($_ -eq '/win32manifest:build/installer.manifest') { '/win32manifest:build/installer-test.manifest' }
        else { $_ }
    }
    $response=Join-Path $project 'build/installer-test.rsp'
    [IO.File]::WriteAllLines($response,@($testArguments | ForEach-Object {'"'+$_+'"'}),(New-Object Text.UTF8Encoding($true)))
    & 'C:/Windows/Microsoft.NET/Framework64/v4.0.30319/csc.exe' ('@'+$response)
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo compilar la autoprueba del instalador.' }
    $coreDirectory = 'dist/obs-news-ticker-nexus/bin/64bit'
    Copy-Item -LiteralPath $files.core -Destination "$coreDirectory/nexus-twitch-core.dll" -Force
    Get-FileHash -LiteralPath $destination | ForEach-Object { $_.Hash.ToLowerInvariant()+'  '+(Split-Path $_.Path -Leaf) } | Set-Content dist/SHA256SUMS.txt -Encoding ascii
    Write-Output $destination
} finally { Pop-Location }
