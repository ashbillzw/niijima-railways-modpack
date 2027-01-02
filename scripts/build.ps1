param([ValidateSet('pack', 'test', 'all', 'server', 'launcher', 'admin-launcher', 'fcl')][string]$Mode = 'pack',
      [string]$Client, [string]$Release, [string]$Targets = 'pcl,launcher',
      [ValidatePattern('^[1-9][0-9]{0,3}$')][string]$Beta, [switch]$KeepOfflineMenu)

$ErrorActionPreference = 'Stop'
$Repo = Split-Path $PSScriptRoot -Parent
$Build = Join-Path $Repo 'build'
$Cache = Join-Path $Build 'cache'
$Staging = Join-Path $Build 'staging'
$Utf8 = New-Object System.Text.UTF8Encoding($false)

function Invoke-Checked($Program, [string[]]$Arguments) {
    & $Program @Arguments | Out-Host
    if ($LASTEXITCODE -ne 0) { throw "$Program failed (exit $LASTEXITCODE)." }
}

function Read-Index($Pack) {
    Get-Content -LiteralPath (Join-Path $Pack 'modrinth.index.json') -Raw -Encoding UTF8 | ConvertFrom-Json
}

function Write-Index($Pack, $Index) {
    [IO.File]::WriteAllText((Join-Path $Pack 'modrinth.index.json'), ($Index | ConvertTo-Json -Depth 100), $Utf8)
}

function Sync-PackVersion($Pack, $Index) {
    $title = [string]$Index.name
    if (-not $title -or $title -match "['\r\n]") { throw 'Invalid pack display name.' }
    $targets = @(
        @{ Path = 'overrides/config/fancymenu/options.txt'; Pattern = "(?m)^([ \t]*S:custom_window_title[ \t]*=[ \t]*')[^'\r\n]*('[ \t]*;[ \t]*\r?)$" },
        @{ Path = 'overrides/config/fancymenu/assets/copyright.txt'; Pattern = '(?m)^([ \t]*)新岛铁道[ \t]+v[^\r\n]*?([ \t]*\r?)$' }
    )
    $updates = foreach ($target in $targets) {
        $path = Join-Path $Pack $target.Path
        $text = [IO.File]::ReadAllText($path)
        $pattern = [regex]$target.Pattern
        if ($pattern.Matches($text).Count -ne 1) { throw "Expected one pack version entry: $path" }
        $updated = $pattern.Replace($text, [System.Text.RegularExpressions.MatchEvaluator]{
            param($match)
            $match.Groups[1].Value + $title + $match.Groups[2].Value
        })
        @{ Path = $path; Text = $updated }
    }
    # Stamp the staged marker before registration adds the pack-id and channel.
    $markerPath = Join-Path $Pack 'overrides/niijima-pack.json'
    $marker = [IO.File]::ReadAllText($markerPath) | ConvertFrom-Json
    $marker | Add-Member -NotePropertyName displayVersion -NotePropertyValue ("v" + $Index.versionId) -Force
    [IO.File]::WriteAllText($markerPath, ($marker | ConvertTo-Json -Depth 100), $Utf8)
    Write-Index $Pack $Index
    foreach ($update in $updates) { [IO.File]::WriteAllText($update.Path, $update.Text, $Utf8) }
}

function Get-WebOrigin($Config) {
    $data = [IO.File]::ReadAllText((Join-Path $Config 'trainresync/endpoints.json')) | ConvertFrom-Json
    $origin = [string]$data.webBaseUrl
    $uri = [uri]$origin
    if (!$uri.IsAbsoluteUri -or $uri.Scheme -ne 'https' -or !$uri.Host -or $uri.Port -lt 1 -or
        $uri.UserInfo -or $origin -cne $uri.GetLeftPart([UriPartial]::Authority)) {
        throw 'Expected a canonical HTTPS origin in endpoints.json.'
    }
    return $origin
}

function Sync-PackEndpoints($Pack) {
    $config = Join-Path $Pack 'overrides/config'
    $overlay = Join-Path $config 'fancymenu/customization/drippy_loading_overlay_layout.txt'
    if (!(Test-Path -LiteralPath $overlay)) { return }
    $layout = [IO.File]::ReadAllText($overlay)
    if (!$layout.Contains('{{webBaseUrl}}')) { return } # Older branches
    $origin = Get-WebOrigin $config
    [IO.File]::WriteAllText($overlay, $layout.Replace('{{webBaseUrl}}', $origin), $Utf8)
}

function Test-CachedFile($Path, $Entry) {
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return $false }
    if ((Get-Item -LiteralPath $Path).Length -ne $Entry.fileSize) { return $false }
    foreach ($algorithm in @('sha1', 'sha512')) {
        if ((Get-FileHash -LiteralPath $Path -Algorithm $algorithm).Hash -ne $Entry.hashes.$algorithm) { return $false }
    }
    return $true
}

function Get-CachedFile($Entry) {
    if ($Entry.hashes.sha512 -notmatch '^[a-fA-F0-9]{128}$' -or $Entry.hashes.sha1 -notmatch '^[a-fA-F0-9]{40}$') {
        throw "Missing or invalid index hashes: $($Entry.path)"
    }
    $file = Join-Path $Cache $Entry.hashes.sha512.ToLowerInvariant()
    if (Test-CachedFile $file $Entry) {
        Write-Host "Cache: $($Entry.path)"
        return $file
    }
    $partial = "$file.$([guid]::NewGuid().ToString('N')).part"
    try {
        # Try each listed mirror once; do not retry the same slow or failed source.
        foreach ($url in $Entry.downloads) {
            try {
                Write-Host "Download: $url"
                Invoke-WebRequest -Uri $url -OutFile $partial -UseBasicParsing -TimeoutSec 60
                if (-not (Test-CachedFile $partial $Entry)) { throw 'Downloaded size or hash does not match the index.' }
                Move-Item -LiteralPath $partial -Destination $file -Force
                return $file
            } catch {
                Write-Warning "$url : $($_.Exception.Message)"
            }
        }
        throw "Download failed: $($Entry.path). Put the matching file at $file and run again."
    } finally {
        if (Test-Path -LiteralPath $partial) { Remove-Item -LiteralPath $partial }
    }
}

function Expand-Index($Pack, $Index, [bool]$AllFiles) {
    $remaining = @()
    $allowedHosts = 'cdn.modrinth.com', 'github.com', 'raw.githubusercontent.com', 'gitlab.com'
    foreach ($entry in $Index.files) {
        if (-not $AllFiles) {
            $links = @($entry.downloads | Where-Object {
                $uri = [uri]$_
                $uri.Scheme -eq 'https' -and $uri.Host -in $allowedHosts
            })
            if ($links.Count) {
                $entry.downloads = $links
                $remaining += $entry
                continue
            }
        }
        $path = [string]$entry.path
        if (-not $path -or $path -match '[:\\]' -or $path.StartsWith('/') -or @($path.Split('/') | Where-Object { $_ -in @('', '.', '..') }).Count) {
            throw "Invalid index path: $path"
        }
        $cached = Get-CachedFile $entry
        $target = Join-Path (Join-Path $Pack 'overrides') $path
        # Existing overrides take precedence during installation; preserve them.
        if (-not (Test-Path -LiteralPath $target)) {
            New-Item -ItemType Directory -Path (Split-Path $target -Parent) -Force | Out-Null
            Copy-Item -LiteralPath $cached -Destination $target
        }
    }
    $Index.files = $remaining
    Write-Index $Pack $Index
}

function Set-TestOptions($Pack) {
    $path = Join-Path $Pack 'overrides/options.txt'
    $lines = if (Test-Path -LiteralPath $path) { @([IO.File]::ReadAllLines($path)) } else { @() }
    # Minecraft 1.20.1: sensitivity displays value * 200%; FOV stores (degrees - 70) / 40.
    $settings = [ordered]@{ soundCategory_music = '0.1'; fov = '1.0'; mouseSensitivity = '0.25' }
    foreach ($key in $settings.Keys) {
        $lines = @($lines | Where-Object { -not $_.StartsWith($key + ':', [StringComparison]::Ordinal) })
        $lines += $key + ':' + $settings[$key]
    }
    New-Item -ItemType Directory -Path (Split-Path $path -Parent) -Force | Out-Null
    [IO.File]::WriteAllLines($path, [string[]]$lines, $Utf8)
    Write-Host 'Test defaults: music 10%, FOV 110 degrees, mouse sensitivity 50%.'
}

function Test-MigrationDefaults($Pack) {
    $root = Join-Path $Pack 'overrides'
    try {
        $meta = Get-Content -LiteralPath (Join-Path $root 'niijima-pack.json') -Raw -Encoding UTF8 | ConvertFrom-Json
        $settings = $meta.migration.files | Where-Object { $_.path -eq 'options.txt' }
        $last = 0
        foreach ($rule in $settings.defaults) {
            if ($rule.channel -and $rule.channel -ne 'master') { continue }
            foreach ($range in $rule.fromPackIds) {
                if ($range -match '^(?:@[1-9]\d*-)?([1-9]\d*)$' -and [uint64]$Matches[1] -gt $last) {
                    $last = [uint64]$Matches[1]
                    $file = $rule.file
                }
            }
        }
        if (!$last -or $file -notmatch '^ashbill/migration/options\.txt\.defaults\.\d+$') { throw '缺少可核对的普通版基准' }
        $old = $Utf8.GetString([IO.File]::ReadAllBytes((Join-Path $root $file))).Replace("`r`n", "`n")
        $new = $Utf8.GetString([IO.File]::ReadAllBytes((Join-Path $root 'options.txt'))).Replace("`r`n", "`n")
        if ($old.Length -and $old.Equals($new)) { return }
        Write-Warning "当前 options.txt 与 master/$last 的 $file 不同。请核对实际发行包，手动补充迁移基准和编号。"
    } catch {
        Write-Warning "无法核对 options.txt 迁移基准，请手动检查编号范围。$_"
    }
}

function Set-TestWorldRules($Pack) {
    $path = Join-Path $Pack 'overrides/kubejs/server_scripts/test_world_defaults.js'
    if (Test-Path -LiteralPath $path) { throw "Reserved test script already exists: $path" }
    $script = @'
// Generated only for build-test. Applied on every local/server world startup.
ServerEvents.loaded(event => {
    event.server.runCommandSilent('gamerule doDaylightCycle false')
    event.server.runCommandSilent('gamerule doWeatherCycle false')
    event.server.runCommandSilent('time set day')
    event.server.runCommandSilent('weather clear')
})
'@
    New-Item -ItemType Directory -Path (Split-Path $path -Parent) -Force | Out-Null
    [IO.File]::WriteAllText($path, $script, $Utf8)
    Write-Host 'Test world defaults: daylight/weather cycles disabled, day, clear.'
}


function Test-ServerList($Pack) {
    $path = Join-Path $Pack 'overrides/servers.dat'
    if (Test-Path -LiteralPath ($path + '_old')) { throw 'Remove servers.dat_old from the pack.' }

    # Minecraft 1.20.1 writes an uncompressed NBT list of compounds with byte/string fields.
    $reader = [IO.BinaryReader]::new([IO.File]::OpenRead($path))
    function Read-NbtString {
        $size = 256 * $reader.ReadByte() + $reader.ReadByte()
        return $Utf8.GetString($reader.ReadBytes($size))
    }
    try {
        if ($reader.ReadByte() -ne 10 -or (Read-NbtString) -ne '' -or
            $reader.ReadByte() -ne 9 -or (Read-NbtString) -cne 'servers' -or $reader.ReadByte() -ne 10) {
            throw 'Unexpected servers.dat format.'
        }
        $count = [Net.IPAddress]::NetworkToHostOrder($reader.ReadInt32())
        for ($i = 0; $i -lt $count; $i++) {
            while (($tag = $reader.ReadByte()) -ne 0) {
                $key = Read-NbtString
                if ($tag -eq 8 -and $key -cne 'hidden') { [void](Read-NbtString); continue }
                if ($tag -ne 1) { throw "Unexpected servers.dat field type $tag." }
                if ($reader.ReadByte() -ne 0 -and $key -ceq 'hidden') {
                    throw 'Remove hidden connection history from pack/overrides/servers.dat.'
                }
            }
        }
        if ($count -lt 1 -or $reader.ReadByte() -ne 0 -or $reader.BaseStream.Position -ne $reader.BaseStream.Length) {
            throw 'Unexpected servers.dat contents.'
        }
    } finally { $reader.Dispose() }
}

function Compress-Pack($Pack, $Name, $Work) {
    $archive = Join-Path $Work 'pack.zip'
    Push-Location -LiteralPath $Pack
    try { Invoke-Checked '7z' @('a', '-tzip', $archive, '.\*') }
    finally { Pop-Location }
    $destination = Join-Path $Build $Name
    Move-Item -LiteralPath $archive -Destination $destination -Force
    Write-Host "Built: $destination"
}

function Build-Server {
    $python = $env:NIIJIMA_PYTHON
    $options = @('-X', 'utf8', '-B', (Join-Path $Repo 'scripts/build_server.py'))
    if (!$python) {
        if (Get-Command py -ErrorAction SilentlyContinue) {
            $python = 'py'
            $options = @('-3') + $options
        } else { $python = 'python' }
    }
    $json = & $python @options --requirements
    if ($LASTEXITCODE -ne 0) { throw 'Cannot resolve server files.' }
    foreach ($entry in ($json | ConvertFrom-Json).files) { Get-CachedFile $entry | Out-Null }
    if ($Beta) { $options += @('--beta', $Beta) }
    if ($Client) { $options += @('--client', $Client) }
    if ($Release) { $options += @('--release', $Release) }
    Invoke-Checked $python $options
}

function Merge-AdminPack($Pack, $Index, $Admin) {
    $extra = Get-Content -LiteralPath (Join-Path $Admin 'modrinth.files.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($extra.files -isnot [array] -or !$extra.files.Count) { throw 'Expected a non-empty pack-admin files array.' }
    $overrides = Join-Path $Pack 'overrides'
    $configs = @(
        'config/tweakerge.json',
        'config/fancymenu/customization/niijima_admin_pause.txt',
        'config/fancymenu/customization/niijima_admin.txt',
        'config/fancymenu/assets/admin-tools.png',
        'config/fancymenu/assets/admin-tools-hover.png',
        'kubejs/assets/niijima_admin/lang/zh_cn.json',
        'kubejs/assets/niijima_admin/lang/en_us.json',
        'kubejs/assets/niijima_admin/lang/ja_jp.json'
    )
    $paths = [Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
    $sorted = [Collections.Generic.SortedDictionary[string,object]]::new([StringComparer]::OrdinalIgnoreCase)
    foreach ($entry in @($Index.files) + @($extra.files)) {
        $path = [string]$entry.path
        if (!$path -or $path -match '[:\\]|(^|/)\.{0,2}(/|$)|[. ](/|$)') { throw "Invalid index path: $path" }
        if (!$paths.Add($path)) { throw "Duplicate index path: $path" }
        $hosts = foreach ($url in $entry.downloads) { ([uri]$url).Host }
        $group = if ($hosts -contains 'cdn.modrinth.com') { 0 } elseif ($hosts -like '*.forgecdn.net') { 1 } else { 2 }
        $sorted.Add("$group/$path", $entry)
    }
    foreach ($config in $configs) {
        if ($paths.Contains($config)) { throw "Indexed admin config: $config" }
    }
    foreach ($path in @($extra.files.path) + $configs) {
        if (Test-Path -LiteralPath (Join-Path $overrides $path)) { throw "Admin path already in overrides: $path" }
    }
    $Index.files = @($sorted.Values)
    foreach ($config in $configs) {
        $dest = Join-Path $overrides $config
        [void][IO.Directory]::CreateDirectory((Split-Path $dest -Parent))
        Copy-Item -LiteralPath (Join-Path $Admin "overrides/$config") -Destination $dest
    }
    $fm = Join-Path $overrides 'config/fancymenu'
    $screens = Join-Path $fm 'custom_gui_screens.txt'
    $menus = Join-Path $fm 'customizablemenus.txt'
    if ([IO.File]::ReadAllText($screens) -match 'identifier\s*=\s*niijima_admin\b') { throw 'Duplicate admin screen.' }
    [IO.File]::AppendAllText($screens, "`n" + [IO.File]::ReadAllText((Join-Path $Admin 'admin-screen.txt')), $Utf8)
    if ([IO.File]::ReadAllText($menus) -notmatch 'net\.minecraft\.client\.gui\.screens\.PauseScreen\s*\{') {
        [IO.File]::AppendAllText($menus, "`nnet.minecraft.client.gui.screens.PauseScreen {`n}`n", $Utf8)
    }
    $key = [IO.File]::ReadAllText((Join-Path $Build 'admin-guide.path')).Trim()
    if ($key -cnotmatch '^[0-9a-f]{32}$') { throw 'Expected a 32 digit lowercase hex path in build/admin-guide.path.' }
    $origin = Get-WebOrigin (Join-Path $overrides 'config')
    $page = Join-Path $fm 'customization/niijima_admin.txt'
    $layout = [IO.File]::ReadAllText($page).Replace('{{webBaseUrl}}', $origin).Replace('{{adminPath}}', $key)
    [IO.File]::WriteAllText($page, $layout, $Utf8)
}

function Build-Pack($Commit, $Suffix, $Label, [string]$Kind) {
    $work = Join-Path $Staging ([guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $work -Force | Out-Null
    try {
        $pack = Join-Path $work 'pack'
        if ($Commit) {
            $tar = Join-Path $work 'source.tar'
            $sources = @('pack')
            if ($Suffix -eq '.a') { $sources += 'pack-admin' }
            Invoke-Checked 'git' (@('-C', $Repo, 'archive', '--format=tar', "--output=$tar", $Commit) + $sources)
            Invoke-Checked '7z' @('x', $tar, "-o$work", '-y')
        } else {
            Copy-Item -LiteralPath (Join-Path $Repo 'pack') -Destination $pack -Recurse
        }
        if ($Suffix -eq '.f') {
            $python = if ($env:NIIJIMA_PYTHON) { $env:NIIJIMA_PYTHON } else { 'python' }
            Invoke-Checked $python @('-X', 'utf8', '-B', (Join-Path $Repo 'scripts/fcl.py'), $pack)
        }
        $index = Read-Index $pack
        if ($Suffix -eq '.a') {
            $sourceRoot = if ($Commit) { $work } else { $Repo }
            Merge-AdminPack $pack $index (Join-Path $sourceRoot 'pack-admin')
        }
        $version = [string]$index.versionId -replace '^(\d+\.\d+)\.0(?=\.|$)', '$1'
        if ($version -match '^1\.6(?:\.\d+)?\.ab$') { throw 'The 1.6 .ab edition has been retired.' }
        if ($Beta) { $version += '.beta{0:D2}' -f [int]$Beta }
        if ($Suffix -and -not $version.EndsWith($Suffix)) { $version += $Suffix }
        if ($Commit -or $Suffix -or $version -ne $index.versionId) {
            $index.versionId = $version
            $index.name = "新岛铁道 v$version$Label"
        }
        if ($Commit) {
            # .p is file-only. Modrinth keeps .m inside the pack and uses .mrpack alone on disk.
            $extension = if ($Kind -eq 'modrinth') { 'mrpack' } elseif ($Kind -eq 'launcher') { 'launcher.zip' } elseif ($Suffix -eq '.f') { 'zip' } else { 'p.zip' }
            $fileVersion = if ($Kind -eq 'modrinth') { $version -replace '\.m$', '' } else { $version }
            $name = "新岛铁道 v$fileVersion.$extension"
            if ($name.IndexOfAny([IO.Path]::GetInvalidFileNameChars()) -ge 0) { throw "Invalid output name: $name" }
        } elseif ($Suffix -eq '.a') {
            $name = 'pack-admin-launcher.zip'
        } elseif ($Suffix -eq '.f') {
            $name = 'pack-fcl.zip'
        } else {
            $name = if ($Kind -eq 'test') { 'pack-test.zip' } elseif ($Kind -eq 'launcher') { 'pack-launcher.zip' } else { 'pack.zip' }
        }
        if ($Kind -eq 'test') {
            if ([string]$index.versionId -notmatch '^(\d+\.\d+)') { throw 'Invalid base version for test build.' }
            $baseVersion = $Matches[1]
            $sequencePath = Join-Path $Build "test-sequence-$baseVersion.txt"
            $sequence = if (Test-Path -LiteralPath $sequencePath) { [int](Get-Content -LiteralPath $sequencePath -Raw) + 1 } else { 1 }
            $index.versionId = '{0}.test{1:D4}' -f $baseVersion, $sequence
            $index.name = "新岛铁道 v$($index.versionId)"
        }
        # Shared by all variants; a future full release must keep this step too.
        Sync-PackVersion $pack $index
        Sync-PackEndpoints $pack
        if ($Kind -in @('test', 'modrinth', 'launcher')) { Expand-Index $pack $index ($Kind -ne 'modrinth') }
        if ($Kind -eq 'test') {
            Set-TestOptions $pack
            Set-TestWorldRules $pack
            Copy-Item -LiteralPath (Join-Path $Repo 'helper-mods/niijima-test/dist/niijima-client-test.jar') -Destination (Join-Path $pack 'overrides/mods')
            $minescript = Join-Path $Build 'local-test-mods/minescript-forge-1.20.1-4.0.jar'
            if (Test-Path -LiteralPath $minescript -PathType Leaf) {
                Copy-Item -LiteralPath $minescript -Destination (Join-Path $pack 'overrides/mods')
            }
        }
        if ($Suffix -ne '.f' -and (!$Commit -or $Suffix -in @('', '.m'))) { Test-MigrationDefaults $pack }
        Test-ServerList $pack
        Compress-Pack $pack $name $work
        if ($Kind -eq 'test') { [IO.File]::WriteAllText($sequencePath, [string]$sequence, $Utf8) }
    } finally {
        # Only remove the unique staging directory created by this invocation.
        $resolved = [IO.Path]::GetFullPath($work)
        $boundary = [IO.Path]::GetFullPath($Staging).TrimEnd('\') + '\'
        if (-not $resolved.StartsWith($boundary, [StringComparison]::OrdinalIgnoreCase)) { throw "Unexpected staging path: $work" }
        Remove-Item -LiteralPath $resolved -Recurse -Force
    }
}

function Confirm-StandardAOfflineMenu {
    $python = if ($env:NIIJIMA_PYTHON) { $env:NIIJIMA_PYTHON } else { 'python' }
    & $python -X utf8 -B (Join-Path $Repo 'scripts/build-game-menu.py') --check | Out-Host
    if ($LASTEXITCODE -eq 3) {
        if (!$KeepOfflineMenu) {
            throw 'Ask AshBill whether to update base.html and offline menu assets first. For an approved skip only, rerun with -KeepOfflineMenu.'
        }
        Write-Host 'Keeping the current offline menu for this release.'
    } elseif ($LASTEXITCODE -ne 0) {
        throw "Offline menu check failed ($LASTEXITCODE)."
    }
    Write-Host 'Standard A: confirm approved Yukisaki client versions with AshBill against actual beta versions and dates before release.'
}

function Get-BatchJobs {
    $selected = @($Targets.Split(',') | ForEach-Object { $_.Trim().ToLowerInvariant() } | Select-Object -Unique)
    if ($selected.Count -eq 1 -and $selected[0] -eq 'standard-a') {
        Confirm-StandardAOfflineMenu
        $selected = @('launcher', 'admin-launcher', 'pcl', 'modrinth')
    }
    $head = git -C $Repo rev-parse --verify HEAD
    if ($LASTEXITCODE -ne 0) { throw 'A committed pack source is required.' }
    $inputs = @('pack', 'server', 'scripts', 'updater/update.py', 'build-all.bat')
    if ($selected -contains 'admin-launcher') { $inputs += 'pack-admin' }
    $changed = git -C $Repo status --porcelain --untracked-files=all -- @inputs
    if ($LASTEXITCODE -ne 0 -or $changed) {
        throw 'Batch builds require clean pack, server and build sources. Use a single local build for uncommitted work.'
    }
    $version = [string](Read-Index (Join-Path $Repo 'pack')).versionId -replace '^(\d+\.\d+)\.0$', '$1'
    if ($version -notmatch '^\d+\.\d+(?:\.\d+)?$') { throw "Expected a regular release version, got '$version'." }

    foreach ($target in $selected) {
        $commit = $head
        $suffix = $label = ''
        $kind = 'pack'
        switch ($target) {
            'pcl' {}
            'launcher' { $kind = 'launcher' }
            'modrinth' { $kind = 'modrinth'; $suffix = '.m' }
            'admin-launcher' { $suffix = '.a'; $kind = 'launcher' }
            'fcl' { $suffix = '.f' }
            default { throw "Unknown target '$target'. Use standard-a alone or a list of pcl, launcher, modrinth, admin-launcher or fcl." }
        }
        if ($suffix -eq '.a') { $label = ' 管理员版' }
        @{ Commit = $commit; Suffix = $suffix; Label = $label; Kind = $kind }
    }
}

# Allow local, offline function tests without running the build entry point.
if ($MyInvocation.InvocationName -eq '.') { return }
try {
    $legacyOutput = Join-Path $Repo 'output'
    if (Test-Path -LiteralPath $legacyOutput) {
        Write-Warning "旧打包目录仍存在：$legacyOutput。当前产物在 build/，请删除旧 output/；脚本不会自动删除。"
    }
    if ($Mode -ne 'server') { Get-Command 7z -ErrorAction Stop | Out-Null }
    if ($Mode -ne 'server' -and ($PSBoundParameters.ContainsKey('Client') -or $PSBoundParameters.ContainsKey('Release'))) {
        throw 'Use build-server.bat for -Client and -Release.'
    }
    if ($Mode -ne 'all' -and $PSBoundParameters.ContainsKey('Targets')) { throw '-Targets requires -Mode all.' }
    if ($Beta -and $Mode -notin @('all','server')) { throw '-Beta requires -Mode all or server.' }
    if ($Mode -eq 'all') {
        if ($Beta -and !$PSBoundParameters.ContainsKey('Targets')) { $Targets = 'launcher,admin-launcher' }
        $jobs = @(Get-BatchJobs)
    }
    New-Item -ItemType Directory -Path $Build, $Cache, $Staging -Force | Out-Null
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    if ($Mode -eq 'all') {
        foreach ($job in $jobs) { Build-Pack @job }
    } elseif ($Mode -eq 'server') {
        Build-Server
    } elseif ($Mode -eq 'admin-launcher') {
        Build-Pack '' '.a' ' 管理员版' 'launcher'
    } elseif ($Mode -eq 'fcl') {
        Build-Pack '' '.f' '' 'pack'
    } else {
        Build-Pack '' '' '' $Mode
    }
    exit 0
} catch {
    Write-Host "Build failed: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}
