# ============================================================
# 用官方 SysML v2 Pilot 校验模型（语法 + 语义）
# 用法： .\validate-model.ps1 models\RoomBooking.sysml
# 依赖： C:\sysmlcheck 里的 kernel（见 03_环境与工具.md）
# ============================================================
param([string]$Model = "models\RoomBooking.sysml")
$ErrorActionPreference = "Continue"
$Here = Split-Path -Parent $MyInvocation.MyCommand.Path
$Tools = Join-Path $Here "tools"
$Runtime = "C:\sysmlcheck"
$KernelJar = Join-Path $Runtime "kernel\sysml\jupyter-sysml-kernel-0.63.1-all.jar"
$Lib = Join-Path $Runtime "kernel\sysml\sysml.library"
$JdkBin = "C:\Program Files\Eclipse Adoptium\jdk-21.0.10.7-hotspot\bin"
if (-not (Test-Path "$JdkBin\java.exe")) { $JdkBin = "java" }

# Pilot 解析器对非 ASCII 路径不稳定，运行时固定在 C:\sysmlcheck
if (-not (Test-Path $KernelJar)) {
    Write-Host "[error] 未找到运行时：$KernelJar" -ForegroundColor Red
    Write-Host "  按 03_环境与工具.md 第 2 节下载 kernel 0.63.1 并解压到 $Runtime\kernel" -ForegroundColor Yellow
    exit 1
}
Copy-Item (Join-Path $Tools "ValidateSysML.class") $Runtime -Force -ErrorAction SilentlyContinue
Copy-Item (Join-Path $Tools "log4j.properties") $Runtime -Force -ErrorAction SilentlyContinue
if (-not (Test-Path (Join-Path $Runtime "log4j.properties"))) {
    Copy-Item (Join-Path $Tools "_tooling\log4j.properties") $Runtime -Force -ErrorAction SilentlyContinue
}

$Target = Join-Path $Here $Model
if (-not (Test-Path $Target)) { Write-Host "[error] 找不到模型: $Target" -ForegroundColor Red; exit 1 }
Copy-Item $Target (Join-Path $Runtime "_target.sysml") -Force

$env:SYSML_LIBRARIES = $Lib
Push-Location (Join-Path $Runtime "kernel\sysml")
& "$JdkBin\java.exe" -Xss64m -cp "$Runtime;$KernelJar" ValidateSysML "$Runtime\_target.sysml" 2>&1 |
    Select-String -Pattern "RESULT|SYNTAX|SEMANTIC|WARN|LIB\]"
Pop-Location
