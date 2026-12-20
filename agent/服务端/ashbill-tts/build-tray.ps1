$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$csc=Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
& $csc /nologo /target:winexe /optimize+ /codepage:65001 /out:AshBillTTS.exe /reference:System.Windows.Forms.dll /reference:System.Drawing.dll Tray.cs
if ($LASTEXITCODE) { throw 'Tray compilation failed' }
