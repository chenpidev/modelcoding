# ============================================================
# 用官方 SysML v2 Pilot 把模型渲染成图（SVG -> PNG）
# 用法： .\render-model.ps1 models\RoomBooking.sysml
#        .\render-model.ps1 models\RoomBooking.sysml "Pkg::A,Pkg::B"
# 依赖： C:\sysmlcheck 里的 kernel（见 04_环境与工具.md）
# ============================================================
param(
    [string]$Model = "models\RoomBooking.sysml",
    [string]$Elements = ""
)
$ErrorActionPreference = "Continue"
$Here = Split-Path -Parent $MyInvocation.MyCommand.Path
$Tools = Join-Path $Here "tools"
$OutDir = Join-Path $Here "output"
$Runtime = "C:\sysmlcheck"
$KernelJar = Join-Path $Runtime "kernel\sysml\jupyter-sysml-kernel-0.63.1-all.jar"
$Lib = Join-Path $Runtime "kernel\sysml\sysml.library"
$JdkBin = "C:\Program Files\Eclipse Adoptium\jdk-21.0.10.7-hotspot\bin"
if (-not (Test-Path "$JdkBin\java.exe")) { $JdkBin = "java" }
$Py = Join-Path $Here ".venv\Scripts\python.exe"
if (-not (Test-Path $Py)) { $Py = "python" }

if (-not (Test-Path $KernelJar)) {
    Write-Host "[error] 未找到运行时：$KernelJar" -ForegroundColor Red
    Write-Host "  按 04_环境与工具.md 第 2 节准备 $Runtime\kernel" -ForegroundColor Yellow
    exit 1
}
if (-not (Test-Path (Join-Path $Runtime "RenderSysML.class"))) {
    Copy-Item (Join-Path $Tools "RenderSysML.java") $Runtime -Force
    & "$JdkBin\javac.exe" -encoding UTF-8 -cp $KernelJar -d $Runtime (Join-Path $Runtime "RenderSysML.java")
}

$Target = Join-Path $Here $Model
if (-not (Test-Path $Target)) { Write-Host "[error] 找不到模型: $Target" -ForegroundColor Red; exit 1 }
$base = [IO.Path]::GetFileNameWithoutExtension($Model)
$asciiModel = Join-Path $Runtime ("_" + $base + ".sysml")
Copy-Item $Target $asciiModel -Force
New-Item -ItemType Directory -Path $OutDir -Force | Out-Null
$asciiOut = Join-Path $Runtime "_render_out"
New-Item -ItemType Directory -Path $asciiOut -Force | Out-Null
Get-ChildItem $asciiOut -File -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue

$env:SYSML_LIBRARIES = $Lib
$jargs = @("-Xss64m", "-cp", "$Runtime;$KernelJar", "RenderSysML", $asciiModel, $asciiOut)
if ($Elements -ne "") { $jargs += $Elements }

Push-Location (Join-Path $Runtime "kernel\sysml")
try {
    & "$JdkBin\java.exe" @jargs 2>&1 | Select-String -Pattern "VALIDATE|VIZ|TARGET|SEMANTIC|EX\]"
} finally {
    Pop-Location
}

& $Py (Join-Path $Tools "svg2png.py") $asciiOut $OutDir ("_" + $base)

Write-Host ""
Write-Host "输出目录: $OutDir" -ForegroundColor Green
Get-ChildItem $OutDir -File | Select-Object Name, @{n='KB';e={[math]::Round($_.Length/1KB,1)}} | Format-Table -AutoSize
