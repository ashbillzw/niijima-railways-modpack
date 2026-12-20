param([Parameter(Mandatory=$true)][string]$Text,[string]$OutFile='speech.wav',[double]$Speed=1)
$ErrorActionPreference='Stop'
$cfg=Get-Content -Encoding UTF8 -Raw (Join-Path $PSScriptRoot 'config.local.json') | ConvertFrom-Json
$format=[IO.Path]::GetExtension($OutFile).TrimStart('.').ToLowerInvariant()
$key=[IO.File]::ReadAllText((Join-Path $PSScriptRoot 'var/api.key')).Trim()
$body=@{input=$Text;voice=$cfg.voice;model=$cfg.model;response_format=$format;speed=$Speed} | ConvertTo-Json -Compress
$wc=New-Object System.Net.WebClient
$wc.Proxy=$null
$wc.Headers['Content-Type']='application/json'
$wc.Headers['Authorization']='Bearer '+$key
try {
    $bytes=$wc.UploadData("http://127.0.0.1:$($cfg.port)/v1/audio/speech",'POST',[Text.Encoding]::UTF8.GetBytes($body))
    $path=$ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutFile)
    [IO.File]::WriteAllBytes($path,$bytes)
    Get-Item -LiteralPath $path | Select-Object FullName,Length
} finally { $wc.Dispose() }
