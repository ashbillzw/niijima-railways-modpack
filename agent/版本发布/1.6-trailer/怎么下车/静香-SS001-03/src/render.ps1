# Offline orthographic turntable. No display, engine, or external packages needed.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$Model,
    [Parameter(Mandatory=$true)][string]$Out,
    [string]$Yaw='18',
    [double]$Pitch=4,
    [int]$W=1024,
    [int]$H=1536,
    [ValidateRange(1,4)][int]$SS=2,
    [ValidateRange(0,256)][int]$Samples=72,
    [double]$CY=20,
    [double]$Span=43.2,
    [double]$CX=0,
    [double]$CZ=0,
    # Portrait 36 mm image height. 0 keeps the orthographic camera.
    [ValidateRange(0,1000)][double]$Focal=0
)
$ErrorActionPreference='Stop'
$angles=[double[]]@($Yaw.Split(',') | ForEach-Object { [double]::Parse($_, [Globalization.CultureInfo]::InvariantCulture) })
$absoluteModel=$ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Model)
$absoluteOut=$ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Out)
$oldTemp=$env:TEMP
$oldTmp=$env:TMP
try {
    if (-not ('StagePreview.Studio' -as [type])) {
        $env:TEMP=$PSScriptRoot
        $env:TMP=$PSScriptRoot
        $compiler=New-Object System.CodeDom.Compiler.CompilerParameters
        $compiler.CompilerOptions='/optimize+'
        $compiler.GenerateInMemory=$true
        $compiler.ReferencedAssemblies.AddRange([string[]]@('System.dll','System.Core.dll','System.Drawing.dll','System.Web.Extensions.dll'))
        Add-Type -Path (Join-Path $PSScriptRoot 'render.cs') -CompilerParameters $compiler -ErrorAction Stop
    }
} finally {
    $env:TEMP=$oldTemp
    $env:TMP=$oldTmp
}
[StagePreview.Studio]::Draw($absoluteModel,$absoluteOut,$angles,$Pitch,$W,$H,$SS,$Samples,$CX,$CY,$CZ,$Span,$Focal)
