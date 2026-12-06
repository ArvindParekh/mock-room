# Mock Room setup for Windows. Run setup.cmd (double-click it), or from PowerShell:
#   powershell -ExecutionPolicy Bypass -File setup.ps1
# Safe to run again at any time: it only installs what's missing and never overwrites your files.
#
#   -NonInteractive   ask nothing (no name or keys, no sign-in, don't open the app)
#   -NoShortcuts      no Desktop / Start menu shortcuts
#   -NoStartup        don't start the room's server at sign-in (Pair on LeetCode needs it running)
#   -SkipClaude       don't check Claude Code (for automated tests)
param([switch]$NonInteractive, [switch]$NoShortcuts, [switch]$NoStartup, [switch]$SkipClaude)

# Not "Stop": Windows PowerShell 5.1 turns any stderr line of a native command into a terminating error under it.
$ErrorActionPreference = "Continue"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root
$Utf8 = New-Object System.Text.UTF8Encoding $false

function Step($m) { Write-Host ""; Write-Host "== $m" -ForegroundColor Cyan }
function Say($m) { Write-Host "   $m" }
function Ok($m) { Write-Host "   OK  $m" -ForegroundColor Green }
function Warn($m) { Write-Host "   !   $m" -ForegroundColor Yellow }
function Fail($m) { Write-Host ""; Write-Host "Setup stopped: $m" -ForegroundColor Red; if (-not $NonInteractive) { Read-Host "Press Enter to close" | Out-Null }; exit 1 }
function Have($c) { [bool](Get-Command $c -ErrorAction SilentlyContinue) }
function Refresh-Path {
  $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
  foreach ($d in @("$env:USERPROFILE\.local\bin", "$env:ProgramFiles\nodejs", "$env:APPDATA\npm")) {
    if ((Test-Path $d) -and ($env:Path -notlike "*$d*")) { $env:Path += ";$d" }
  }
}
function Winget($id, $what) {
  if (-not (Have winget)) { Fail "$what is missing, and winget (App Installer) isn't here to install it. Install $what yourself, then run setup again." }
  Say "Installing $what with winget (a minute or two)..."
  winget install -e --id $id --scope user --silent --accept-package-agreements --accept-source-agreements | Out-Host
  Refresh-Path
}

Write-Host "Mock Room setup" -ForegroundColor White
Write-Host "Folder: $Root"
Refresh-Path

# ---------- Python 3.12+ ----------
Step "Python"
function Python-Exe {
  $probe = "import sys; print(sys.executable if sys.version_info >= (3, 12) else '')"
  if (Have py) { $o = & py -3 -c $probe 2>$null; if ($LASTEXITCODE -eq 0 -and "$o".Trim()) { return "$o".Trim() } }
  # "python" may be the Microsoft Store stub, which prints nothing and fails; that's handled the same as missing.
  if (Have python) { $o = & python -c $probe 2>$null; if ($LASTEXITCODE -eq 0 -and "$o".Trim()) { return "$o".Trim() } }
  return $null
}
$Python = Python-Exe
if (-not $Python) {
  Winget "Python.Python.3.13" "Python 3.13"
  $Python = Python-Exe
  if (-not $Python) {
    $guess = Join-Path $env:LOCALAPPDATA "Programs\Python\Python313\python.exe"
    if (Test-Path $guess) { $Python = $guess }
  }
}
if (-not $Python) { Fail "Python 3.12 or newer isn't available. Install it from python.org (tick 'Add to PATH'), then run setup again." }
$Pythonw = Join-Path (Split-Path $Python) "pythonw.exe"
if (-not (Test-Path $Pythonw)) { $Pythonw = $Python }
Ok "$(& $Python --version) at $Python"

# ---------- Node 22.13+ (back-end rounds run your server with it) ----------
Step "Node.js"
function Node-Ok {
  if (-not (Have node)) { return $false }
  $v = "$(& node -p "process.versions.node" 2>$null)".Trim().Split(".")
  if ($v.Length -lt 2) { return $false }
  return ([int]$v[0] -gt 22) -or ([int]$v[0] -eq 22 -and [int]$v[1] -ge 13)
}
if (-not (Node-Ok)) {
  Winget "OpenJS.NodeJS.LTS" "Node.js LTS"
  if (-not (Node-Ok)) {
    # Node's installer may not offer a per-user install; this one asks for admin rights.
    Say "Trying a machine-wide install (Windows may ask for permission)..."
    winget install -e --id OpenJS.NodeJS.LTS --silent --accept-package-agreements --accept-source-agreements | Out-Host
    Refresh-Path
  }
}
if (Node-Ok) {
  Ok "Node $(& node --version)"
  Step "Express for back-end rounds"
  Push-Location (Join-Path $Root "mockroom\backend")
  & npm install --no-audit --no-fund --loglevel=error | Out-Host
  $npmOk = ($LASTEXITCODE -eq 0) -and (Test-Path "node_modules\express")
  Pop-Location
  if ($npmOk) { Ok "Express installed" } else { Warn "npm install failed; back-end rounds won't start until it works (run setup again)." }
} else {
  Warn "Node.js 22.13+ isn't installed. Everything works except back-end rounds. Install Node LTS from nodejs.org and run setup again."
}

# ---------- Claude Code (every interviewer, scorer and Pair answer runs on it) ----------
if (-not $SkipClaude) {
  Step "Claude Code"
  if (-not (Have claude)) {
    Say "Claude Code isn't on PATH. Installing it with Anthropic's installer..."
    Invoke-RestMethod https://claude.ai/install.ps1 | Invoke-Expression
    Refresh-Path
  }
  if (-not (Have claude)) { Fail "Claude Code didn't install. See https://docs.claude.com/en/docs/claude-code/setup, then run setup again." }
  $status = "$(& claude auth status 2>$null)"
  if ($status -notmatch '"loggedIn":\s*true') {
    if ($NonInteractive) { Warn "Claude Code isn't signed in. Run: claude auth login" }
    else {
      Say "Claude Code isn't signed in. Opening the sign-in (use the account with your Claude subscription)..."
      & claude auth login
      $status = "$(& claude auth status 2>$null)"
      if ($status -match '"loggedIn":\s*true') { Ok "Signed in" } else { Warn "Still not signed in. Run 'claude auth login' later; the app shows a banner until you do." }
    }
  } else { Ok "Claude Code is installed and signed in" }
}

# ---------- your files ----------
Step "Your files"
foreach ($d in @("data", "sessions\mocks", "sessions\pair", "reps\sets")) { New-Item -ItemType Directory -Force -Path (Join-Path $Root $d) | Out-Null }
foreach ($f in Get-ChildItem (Join-Path $Root "profile\templates") -Filter *.md) {
  $dest = Join-Path $Root "profile\$($f.Name)"
  if (-not (Test-Path $dest)) { Copy-Item $f.FullName $dest }
}
Ok "profile\ (resume.md, stories.md, pitch.md, projects.md): fill these in for the voice rounds"

$EnvFile = Join-Path $Root ".env"
if (-not (Test-Path $EnvFile)) { Copy-Item (Join-Path $Root ".env.example") $EnvFile }
function Env-Get($k) {
  foreach ($line in [IO.File]::ReadAllLines($EnvFile)) { if ($line -match "^\s*$k\s*=\s*(.*)$") { return $Matches[1].Trim() } }
  return ""
}
function Env-Set($k, $v) {
  $lines = [System.Collections.Generic.List[string]]([IO.File]::ReadAllLines($EnvFile))
  $i = $lines.FindIndex([Predicate[string]] { param($l) $l -match "^\s*#?\s*$k\s*=" })
  if ($i -ge 0) { $lines[$i] = "$k=$v" } else { $lines.Add("$k=$v") }
  [IO.File]::WriteAllLines($EnvFile, $lines, $Utf8)
}
if (-not $NonInteractive) {
  if (-not (Env-Get "YOUR_NAME")) {
    $n = Read-Host "   Your first name (the room greets you by it; Enter to skip)"
    if ($n) { Env-Set "YOUR_NAME" $n.Trim() }
  }
  Write-Host ""
  Say "Voice: the room works with Chrome's built-in speech and voice and no keys at all."
  Say "For a much better interviewer, paste free-tier keys below (Enter skips any; edit .env later)."
  Say "Links for each are in .env.example."
  foreach ($k in @("DEEPGRAM_API_KEY", "ASSEMBLY_AI_API_KEY", "ELEVENLABS_API_KEY", "GEMINI_API_KEY")) {
    if (-not (Env-Get $k)) {
      $v = Read-Host "   $k"
      if ($v) { Env-Set $k $v.Trim() }
    }
  }
}
Ok ".env (your keys; never committed)"

# ---------- shortcuts ----------
$Launch = Join-Path $Root "mockroom\launch.py"
$Icon = Join-Path $Root "mockroom\static\icon.ico"
function Shortcut($path, $arguments) {
  $ws = New-Object -ComObject WScript.Shell
  $s = $ws.CreateShortcut($path)
  $s.TargetPath = $Pythonw
  $s.Arguments = $arguments
  $s.WorkingDirectory = $Root
  if (Test-Path $Icon) { $s.IconLocation = $Icon }
  $s.Description = "Mock Room: spoken mock interviews on your Claude"
  $s.Save()
}
if (-not $NoShortcuts) {
  Step "Shortcuts"
  Shortcut (Join-Path ([Environment]::GetFolderPath("Desktop")) "Mock Room.lnk") "-X utf8 `"$Launch`""
  Shortcut (Join-Path ([Environment]::GetFolderPath("Programs")) "Mock Room.lnk") "-X utf8 `"$Launch`""
  Ok "Mock Room on the Desktop and in the Start menu"
}
if (-not $NoStartup) {
  # The server sleeps until something asks; Pair on LeetCode needs it up, so it starts when you sign in.
  Shortcut (Join-Path ([Environment]::GetFolderPath("Startup")) "Mock Room server.lnk") "-X utf8 `"$Launch`" --server"
  Ok "The room's server starts when you sign in (delete 'Mock Room server' in shell:startup to stop that)"
}

# ---------- check ----------
Step "Starting the room"
& $Python -X utf8 $Launch --server
if ($LASTEXITCODE -ne 0) { Fail "the server didn't start. Its log is data\server.log." }
try {
  $r = Invoke-WebRequest -UseBasicParsing -TimeoutSec 5 "http://127.0.0.1:8765/"
  if ($r.StatusCode -eq 200) { Ok "The Mock Room is running at http://127.0.0.1:8765/" }
} catch { Fail "the server isn't answering. Its log is data\server.log." }

Write-Host ""
Write-Host "Done." -ForegroundColor Green
Say "Open 'Mock Room' from the Desktop or Start menu."
Say "Pair (the LeetCode helper): open chrome://extensions, turn on Developer mode, click 'Load unpacked'"
Say "and pick this folder:  $(Join-Path $Root 'pair\extension')"
Say "In Claude Code, run 'claude' in this folder and type /prep for a study partner that drives the room."
if (-not $NonInteractive) {
  & $Pythonw -X utf8 $Launch
  Read-Host "Press Enter to close" | Out-Null
}
