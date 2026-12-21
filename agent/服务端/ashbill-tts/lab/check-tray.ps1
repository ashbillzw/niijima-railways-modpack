$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$test=Join-Path $root ('var\tray-test-'+$PID)
[void][IO.Directory]::CreateDirectory($test)
Set-Location -LiteralPath $test
foreach($name in 'AshBillTTS.exe','service.ps1','worker.py','synthesis.py','server.mjs','runtime.mjs','voices.mjs','relay.mjs','graph.py','mandarin.py','multi.py','speak.ps1') {
    Copy-Item -LiteralPath (Join-Path $root $name) -Destination $test
}
$cfg=Get-Content -Encoding utf8 -Raw (Join-Path $root 'config.local.json')|ConvertFrom-Json
$cfg.PSObject.Properties.Remove('lan')
$socket=[Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback,0)
$socket.Start()
$cfg.port=$socket.LocalEndpoint.Port
$socket.Stop()
$cfg.engine='cpu'
$cfg|ConvertTo-Json -Depth 5 |Set-Content -Encoding utf8 config.local.json
$fn=[Reflection.Assembly]::LoadFrom("$test\AshBillTTS.exe").GetType("Tray").GetMethod("SelectMode",[Reflection.BindingFlags]'Static,NonPublic')
function Set-TestMode([string]$mode) {
    $id=$fn.Invoke($null,@($mode))
    Write-Host $mode $id
    if ((Get-Content var/mode -Raw).Trim() -ne $mode) {throw "did not save $mode"}
    return $id
}
function Assert-Engine([string]$engine){
    for($i=0;$i -lt 100;$i++) {
        $s= & .\service.ps1 status
        if ($s.service -eq 'ashbill-tts' -and [string]$s.engine -eq $engine -and $s.pending -eq 0) {return}
        Start-Sleep -Milliseconds 200
    }
    throw "engine should be $engine"
}
try {
    $first=Set-TestMode 'hour'
    Assert-Engine ''
    & .\speak.ps1 -Text '東京駅です。' -OutFile sample.wav
    Assert-Engine 'cpu'
    if ((Set-TestMode 'instant') -ne $first) {throw 'restarted'}
    Assert-Engine ''
    & .\speak.ps1 -Text '新島駅です。' -OutFile new.wav
    Assert-Engine ''
    if ((Set-TestMode 'resident') -ne $first) {throw 'restarted'}
    Assert-Engine 'cpu'
    if ((Set-TestMode 'off') -ne 0 -or (& .\service.ps1 status) -ne 'stopped') {throw 'off failed'}
    if ((& .\service.ps1 start) -ne 'stopped') {throw 'reopened when off'}
    [void](Set-TestMode 'resident')
    Assert-Engine 'cpu'
    Write-Host 'four tray transitions OK'
} finally { & .\service.ps1 stop }
