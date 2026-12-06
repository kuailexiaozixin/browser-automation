<#
.SYNOPSIS
    Build the official Playwright Extension from local source and register it into
    the daily Microsoft Edge profile via --load-extension. No Chrome Web Store needed.

.DESCRIPTION
    This is the automated replacement for "install from the browser extension store".
    Steps performed:
      1. Locate the bundled extension source at playwright-extension/.
      2. If dist/manifest.json is missing, build it locally (npm + vite). Needs network once.
      3. Verify the built manifest contains the "key" field (which pins the extension ID
         to mmlmfjhmonkocbjadbfplnigmagldckm, identical to the store build).
      4. If the extension is not yet registered in the daily Edge profile, launch Edge once
         with --load-extension to register it persistently, then reopen Edge normally.

.PARAMETER EdgeUserDataDir
    Edge user-data-dir. Defaults to %LOCALAPPDATA%\Microsoft\Edge\User Data.

.PARAMETER SkipBuild
    Skip the build step; require an existing dist/ folder.

.PARAMETER WaitSeconds
    Maximum seconds to poll for Edge to register the extension after launch. Default 30.

.PARAMETER NoRelaunch
    After registration, do NOT reopen Edge normally (leave it closed).

.PARAMETER CheckOnly
    Read-only check: report extension source presence, Edge path, dist state and
    registration state, then exit. No build, no launch, no process termination.

.EXAMPLE
    .\install-playwright-extension.ps1
#>
param(
    [string]$EdgeUserDataDir = "",
    [switch]$SkipBuild,
    [int]$WaitSeconds = 30,
    [switch]$NoRelaunch,
    [switch]$CheckOnly
)

$ErrorActionPreference = 'Stop'

$playwrightExtensionId = 'mmlmfjhmonkocbjadbfplnigmagldckm'

function Write-Step   { param([string]$m) Write-Host "[Install] $m" -ForegroundColor Cyan }
function Write-Success{ param([string]$m) Write-Host "[Install] $m" -ForegroundColor Green }
function Write-Warn   { param([string]$m) Write-Host "[Install] $m" -ForegroundColor Yellow }
function Write-Err    { param([string]$m) Write-Host "[Install] $m" -ForegroundColor Red }

# ---- Resolve paths -------------------------------------------------------
$scriptDir = $PSScriptRoot
# 脚本在 scripts/core 下, 技能根为上两级(scripts 的上级); 扩展源码根目录直放
# playwright-extension/ (扁平布局), 多级兜底: 若两级下无 playwright-extension
# 则取一级上的 scripts 同名目录(历史布局兼容)。
# 注: $PSScriptRoot 在 -File 直调时可信, 但经 run.py 以 -File 转发时仍以脚本
# 文件位置为准。不要按段落拆分再 Combine: 盘符冒号与含空格路径段会被切碎
# (实测拼出 "D: Qoder WorkSpace ...")。直接用 Split-Path -Parent 上跳。
$skillRoot = $null
if ($scriptDir) {
    $skillRoot = Split-Path -Parent (Split-Path -Parent $scriptDir)
    if (-not $skillRoot) { $skillRoot = $scriptDir }
}
$extSrcDir = Join-Path $skillRoot 'playwright-extension'
if (-not (Test-Path $extSrcDir)) {
    # 历史布局兼容: 旧 microsoft-playwright/packages/extension (改名收口前)
    $legacySrc = Join-Path $skillRoot 'microsoft-playwright\packages\extension'
    if (Test-Path $legacySrc) { $extSrcDir = $legacySrc }
}
if (-not (Test-Path $extSrcDir)) {
    $altRoot = Split-Path -Parent $scriptDir
    $altSrc = Join-Path $altRoot 'playwright-extension'
    if (Test-Path $altSrc) { $extSrcDir = $altSrc }
}
$distDir   = Join-Path $extSrcDir 'dist'

if (-not $EdgeUserDataDir) {
    $EdgeUserDataDir = Join-Path $env:LOCALAPPDATA 'Microsoft\Edge\User Data'
}

# ---- Read-only check mode (no build, no launch, no termination) ----------
if ($CheckOnly) {
    $hasSrc = Test-Path $extSrcDir
    Write-Step "CheckOnly: extension source at $extSrcDir exists=$hasSrc"
    $distManifest = Join-Path $distDir 'manifest.json'
    Write-Step "CheckOnly: dist/manifest.json exists=$(Test-Path $distManifest)"
    if (Test-Path $distManifest) {
        try {
            $m = [System.IO.File]::ReadAllText($distManifest, [System.Text.Encoding]::UTF8) | ConvertFrom-Json
            Write-Step "CheckOnly: dist manifest name=$($m.name) version=$($m.version) hasKey=$([bool]$m.key)"
        } catch {
            Write-Warn "CheckOnly: dist manifest parse failed: $_"
        }
    }
    $edgeFound = $null
    # 注: System32\WindowsPowerShell 子进程里 $env:ProgramFiles(x86) 可能取到宿主 32 位值或空,
    # 故用 GetEnvironmentVariable 显式取机器级 ProgramFiles(x86)，兜底取 ProgramFiles（本环境 Edge 装在 32 位目录）。
    $pf86 = [System.Environment]::GetEnvironmentVariable('ProgramFiles(x86)')
    $pfCommon = [System.Environment]::GetEnvironmentVariable('ProgramFiles')
    if (-not $pf86) { $pf86 = $pfCommon }
    $edgeCandidates = @()
    if ($pfCommon) { $edgeCandidates += "$pfCommon\Microsoft\Edge\Application\msedge.exe" }
    if ($pf86) { $edgeCandidates += "$pf86\Microsoft\Edge\Application\msedge.exe" }
    $edgeCandidates += "$env:LOCALAPPDATA\Microsoft\Edge\Application\msedge.exe"
    # 子进程里 GetEnvironmentVariable 取不到 32 位目录值，优先走注册表 App Paths 兜底
    $regAppPaths = @(
        'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\msedge.exe',
        'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\App Paths\msedge.exe'
    )
    foreach ($rp in $regAppPaths) {
        try {
            $rv = (Get-ItemProperty -Path $rp -ErrorAction SilentlyContinue).'(default)'
            if ($rv -and (Test-Path -LiteralPath $rv)) { $edgeFound = $rv; break }
        } catch {}
    }
    if (-not $edgeFound) {
        foreach ($p in $edgeCandidates) { if ($p -and (Test-Path -LiteralPath $p)) { $edgeFound = $p; break } }
    }
    Write-Step "CheckOnly: Edge executable found=$([bool]$edgeFound)${edgeFound:+ path=$edgeFound}"
    $registered = $false
    if (Test-Path $EdgeUserDataDir) {
        $profiles = Get-ChildItem -Directory $EdgeUserDataDir -ErrorAction SilentlyContinue |
            Where-Object { $_.Name -eq 'Default' -or $_.Name -match '^Profile \d+$' }
        foreach ($prof in $profiles) {
            $extFolder = Join-Path $prof.FullName "Extensions\$playwrightExtensionId"
            if (Test-Path $extFolder) {
                $registered = $true
                Write-Step "CheckOnly: profile $($prof.Name) has Extensions/$playwrightExtensionId folder"
            }
            foreach ($prefFile in @('Preferences', 'Secure Preferences')) {
                $pf = Join-Path $prof.FullName $prefFile
                if (Test-Path $pf) {
                    try {
                        $prefs = [System.IO.File]::ReadAllText($pf, [System.Text.Encoding]::UTF8) | ConvertFrom-Json
                        $rec = $prefs.extensions.settings.$playwrightExtensionId
                        if ($rec -and ($rec.PSObject.Properties.Count -gt 0)) {
                            $registered = $true
                            Write-Step "CheckOnly: profile $($prof.Name) $prefFile has settings record for $playwrightExtensionId"
                        }
                    } catch {}
                }
            }
        }
    }
    Write-Step "CheckOnly: extension registered=$registered (user-data-dir=$EdgeUserDataDir)"
    Write-Success "CheckOnly done. No changes made."
    exit 0
}

if (-not (Test-Path $extSrcDir)) {
    Write-Err "Extension source not found: $extSrcDir"
    exit 1
}

# ---- Find Edge executable -------------------------------------------------
function Find-EdgePath {
    $regPaths = @(
        'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\msedge.exe',
        'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\App Paths\msedge.exe'
    )
    foreach ($p in $regPaths) {
        try {
            $v = (Get-ItemProperty -Path $p -ErrorAction SilentlyContinue).'(default)'
            if ($v -and (Test-Path -LiteralPath $v)) { return $v }
        } catch {}
    }
    # 注: System32\WindowsPowerShell 子进程里 $env:ProgramFiles(x86) 可能取到宿主 32 位值或空,
    # 故用 GetEnvironmentVariable 显式取机器级 ProgramFiles(x86)，兜底取 ProgramFiles（本环境 Edge 装在 32 位目录）。
    $pf86common = [System.Environment]::GetEnvironmentVariable('ProgramFiles(x86)')
    if (-not $pf86common) { $pf86common = [System.Environment]::GetEnvironmentVariable('ProgramFiles') }
    $pfCommon = [System.Environment]::GetEnvironmentVariable('ProgramFiles')
    $edgeCandidates = @()
    if ($pfCommon) { $edgeCandidates += "$pfCommon\Microsoft\Edge\Application\msedge.exe" }
    if ($pf86common) { $edgeCandidates += "$pf86common\Microsoft\Edge\Application\msedge.exe" }
    $edgeCandidates += "$env:LOCALAPPDATA\Microsoft\Edge\Application\msedge.exe"
    foreach ($p in $edgeCandidates) { if ($p -and (Test-Path -LiteralPath $p)) { return $p } }
    return $null
}

$edgePath = Find-EdgePath
if (-not $edgePath) {
    Write-Err "Microsoft Edge not found. Please install Edge first."
    exit 1
}
Write-Success "Found Edge: $edgePath"

# ---- Build the extension (unless skipped / already built) ----------------
$distManifest = Join-Path $distDir 'manifest.json'
if ($SkipBuild -and -not (Test-Path $distManifest)) {
    Write-Err "SkipBuild set but dist/manifest.json is missing: $distManifest"
    exit 1
}

if (-not (Test-Path $distManifest)) {
    Write-Step "Building extension from local source (one-time, needs network)..."
    if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
        Write-Err "Node.js is not installed. Please install Node.js (>=20) and rerun."
        exit 1
    }
    $nodeVersion = (node -v).TrimStart('v').Split('.')[0]
    if ([int]$nodeVersion -lt 20) {
        Write-Err "Node.js >= 20 required, found $nodeVersion. Please upgrade Node.js."
        exit 1
    }

    Push-Location $extSrcDir
    try {
        # Install the build toolchain locally so the build does not depend on the
        # monorepo's package manager (pnpm/npm workspace setup). typescript ships the
        # TS->JS transform that build.mjs uses (esbuild is avoided on Windows: its
        # JS API spawns a .less extension script => EFTYPE).
        Write-Step "Installing vite + typescript + react build deps into extension folder..."
        $null = & npm install --no-save --no-audit --no-fund --noproxy '*' vite@^6 typescript@^5 react@^18 react-dom@^18 2>&1
        if ($LASTEXITCODE -ne 0) {
            Write-Err "npm install of build deps failed (exit $LASTEXITCODE). Check network connectivity."
            exit 1
        }
        $buildScript = Join-Path $extSrcDir 'build.mjs'
        if (-not (Test-Path $buildScript)) {
            Write-Err "build script not found: $buildScript"
            exit 1
        }
        Write-Step "Running local build (build.mjs: rollup + typescript, no esbuild)..."
        $null = & node $buildScript 2>&1
        if ($LASTEXITCODE -ne 0) {
            Write-Err "build.mjs failed (exit $LASTEXITCODE). See output above."
            exit 1
        }
    } finally {
        Pop-Location
    }
} else {
    Write-Step "dist/ already exists, skipping build."
}

if (-not (Test-Path $distManifest)) {
    Write-Err "Build did not produce dist/manifest.json: $distManifest"
    exit 1
}

# ---- Verify the manifest pins the extension ID via the "key" field --------
try {
    $manifest = [System.IO.File]::ReadAllText($distManifest, [System.Text.Encoding]::UTF8) | ConvertFrom-Json
    if (-not $manifest.key) {
        Write-Warn "dist/manifest.json has no 'key' field; extension ID may differ from store ID."
    } else {
        Write-Success "manifest.json contains 'key' -> extension ID pinned to $playwrightExtensionId"
    }
} catch {
    Write-Warn "Could not parse dist/manifest.json: $_"
}

# ---- Check whether the extension is already registered --------------------
function Test-ExtensionRegistered {
    param([string]$UserDataDir, [string]$Id)
    if (-not (Test-Path $UserDataDir)) { return $false }
    $entries = Get-ChildItem -Directory $UserDataDir -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -eq 'Default' -or $_.Name -match '^Profile \d+$' }
    foreach ($profile in $entries) {
        # Store/unpacked install leaves an Extensions/<id> folder.
        if (Test-Path (Join-Path $profile.FullName "Extensions\$Id")) { return $true }
        # --load-extension leaves a settings record in Preferences / Secure Preferences.
        foreach ($prefFile in @('Preferences', 'Secure Preferences')) {
            $pf = Join-Path $profile.FullName $prefFile
            if (Test-Path $pf) {
                try {
                    $prefs = [System.IO.File]::ReadAllText($pf, [System.Text.Encoding]::UTF8) | ConvertFrom-Json
                    $rec = $prefs.extensions.settings.$Id
                    if ($rec -and ($rec -is [PSCustomObject]) -and ($rec.PSObject.Properties.Count -gt 0)) {
                        return $true
                    }
                } catch {}
            }
        }
    }
    return $false
}

$alreadyInstalled = Test-ExtensionRegistered -UserDataDir $EdgeUserDataDir -Id $playwrightExtensionId
if ($alreadyInstalled) {
    Write-Success "Playwright Extension already registered in Edge profile. Nothing to do."
} else {
    Write-Step "Extension not yet registered. Will launch Edge once with --load-extension to register it."

    # Close any Edge already using this user-data-dir (a second launch would reuse the
    # running instance and ignore --load-extension). This is a one-time setup step;
    # Edge restores tabs on reopen.
    $running = Get-CimInstance Win32_Process -Filter "Name = 'msedge.exe'" -ErrorAction SilentlyContinue |
        Where-Object { $_.CommandLine -and ($_.CommandLine -replace '"', '') -like "*$EdgeUserDataDir*" }
    if ($running.Count -gt 0) {
        Write-Warn "Closing $($running.Count) running Edge instance(s) for one-time registration..."
        foreach ($proc in $running) {
            try { Stop-Process -Id $proc.ProcessId -Force -ErrorAction SilentlyContinue } catch {}
        }
        Start-Sleep -Seconds 3
    }

    Write-Step "Launching Edge with --load-extension to register the extension..."
    $edgeArgs = @(
        "--load-extension=`"$distDir`"",
        "--user-data-dir=`"$EdgeUserDataDir`"",
        "--no-first-run",
        "--no-default-browser-check",
        "about:blank"
    )
    try {
        $proc = Start-Process -FilePath $edgePath -ArgumentList $edgeArgs -PassThru
    } catch {
        Write-Err "Failed to launch Edge: $_"
        exit 1
    }

    # Poll (do not just sleep) for registration, because Edge flushes Preferences asynchronously.
    $registered = $false
    for ($i = 0; $i -lt $WaitSeconds; $i++) {
        if (Test-ExtensionRegistered -UserDataDir $EdgeUserDataDir -Id $playwrightExtensionId) {
            $registered = $true
            break
        }
        Start-Sleep -Seconds 1
    }
    if (-not $registered) {
        Write-Err "Registration did not complete within $WaitSeconds s. Try increasing -WaitSeconds or run manually."
        exit 1
    }
    Write-Success "Extension registered successfully."

    # Close the flag-launched Edge, then reopen normally so the user's session is clean.
    try { Stop-Process -Id $proc.ProcessId -Force -ErrorAction SilentlyContinue } catch {}
    Start-Sleep -Seconds 2
    if (-not $NoRelaunch) {
        Write-Step "Reopening Edge normally (extension persists)..."
        Start-Process -FilePath $edgePath -ArgumentList "--user-data-dir=`"$EdgeUserDataDir`"" | Out-Null
    }
}

# ---- Done ----------------------------------------------------------------
Write-Host ""
Write-Success "=================================================="
Write-Success "Playwright Extension installed (ID $playwrightExtensionId)"
Write-Success "=================================================="
Write-Host ""
Write-Host "Next steps:" -ForegroundColor White
Write-Host "  1. Open the extension, copy PLAYWRIGHT_MCP_EXTENSION_TOKEN from its status page." -ForegroundColor Gray
Write-Host "  2. Set it:  setx PLAYWRIGHT_MCP_EXTENSION_TOKEN <your_token>" -ForegroundColor Gray
Write-Host "  3. Connect: playwright-cli attach --extension=msedge" -ForegroundColor Gray
Write-Host ""
Write-Warn "This replaces the old 'install from Chrome Web Store' instruction."
