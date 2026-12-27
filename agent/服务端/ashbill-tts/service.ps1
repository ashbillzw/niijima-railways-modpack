param([ValidateSet('start','stop','status','restart','select','recover')] [string]$Action = 'status',
      [ValidateSet('resident','hour','instant','off')] [string]$Mode)
$ErrorActionPreference='Stop'
$cfg = Get-Content (Join-Path $PSScriptRoot 'config.local.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$state = Join-Path $PSScriptRoot 'var'
[void][IO.Directory]::CreateDirectory($state)
$base = "http://127.0.0.1:$($cfg.port)"
function Get-AshBillSpeechStatus {
    $req = [Net.HttpWebRequest]::Create("$base/health")
    $req.Proxy = $null
    $req.Timeout = 4500
    $req.ReadWriteTimeout = 1800
    try { $response=$req.GetResponse() }
    catch [System.Net.WebException] {
        $reason=$_.Exception.GetBaseException()
        if ($_.Exception.Status -eq 'ConnectFailure' -or
            ($reason -is [Net.Sockets.SocketException] -and $reason.SocketErrorCode -eq 'ConnectionRefused')) { return $null }
        throw
    }
    try {
        $reader=[IO.StreamReader]::new($response.GetResponseStream())
        $info=$reader.ReadToEnd() | ConvertFrom-Json
    } finally { $response.Dispose() }
    if ($info.service -ne 'ashbill-tts' -or $info.ok -ne $true -or [int]$info.pid -le 0) {throw "Unexpected health response from $base"}
    return $info
}
$status = Get-AshBillSpeechStatus
$modeFile=Join-Path $state 'mode'
$pidFile=Join-Path $state 'selected.pid'
if ($Action -eq 'recover') {
    # An explicit CLI stop lasts until start, a mode selection, or the next login.
    if (-not $status -and [IO.File]::Exists($pidFile) -and [IO.File]::ReadAllText($pidFile) -eq '0') { return }
    $Action='start'
}
if ($Action -eq 'select') {
    if (-not $Mode) { throw 'Missing mode' }
    $tmp=$modeFile+'.'+$PID
    [IO.File]::WriteAllText($tmp,$Mode)
    if ([IO.File]::Exists($modeFile)) { [IO.File]::Replace($tmp,$modeFile,$modeFile+'.previous') }
    else { [IO.File]::Move($tmp,$modeFile) }
    if ($Mode -eq 'off') { $Action='stop' }
    elseif (-not $status) { $Action='start' }
    elseif (-not $status.policy) { $Action='restart' }
    elseif ($status.policy -ne $Mode) {
        [IO.File]::WriteAllText((Join-Path $state ('mode-'+[int]$status.pid)),'')
        for($i=0; $i -lt 30; $i++) {
            Start-Sleep -Milliseconds 100
            $status=Get-AshBillSpeechStatus
            if ($status.policy -eq $Mode) { break }
        }
    }
}
if ($Action -in 'stop','restart' -and $status) {
    $proc=Get-Process -Id ([int]$status.pid) -ErrorAction Stop
    $marker=Join-Path $state ('stop-'+[int]$status.pid)
    [IO.File]::WriteAllText($marker,'')
    if (-not $proc.WaitForExit(15000)) {throw 'Shutdown pending. Inspect var/service.log.'}
    $status=$null
}
if ($Action -in 'start','restart' -and -not $status -and
    (-not [IO.File]::Exists($modeFile) -or [IO.File]::ReadAllText($modeFile).Trim() -ne 'off')) {
    $node=(Get-Command node.exe -CommandType Application | Select-Object -First 1).Source
    $proc=Start-Process -FilePath $node -WorkingDirectory $PSScriptRoot -ArgumentList 'server.mjs' -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $state 'service.log') -RedirectStandardError (Join-Path $state 'service.err')
    for($i=0; $i -lt 40; $i++) {
        Start-Sleep -Milliseconds 250
        $status=Get-AshBillSpeechStatus
        if ($status -or $proc.HasExited) { break }
    }
    if (-not $status -or $status.pid -ne $proc.Id) {throw 'Could not start. Check var/service.err.'}
}
if ($Mode) {
    if ($Mode -eq 'off' -and -not $status) { $selected=0 }
    elseif ($status.policy -eq $Mode) { $selected=$status.pid }
    else { throw 'Mode not applied' }
    [IO.File]::WriteAllText($pidFile,[string]$selected)
    return $selected
}
if ($Action -ne 'status') {
    [IO.File]::WriteAllText($pidFile,[string][int]$status.pid)
}
if ($status) { $status } else { 'stopped' }
