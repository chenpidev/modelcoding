# ============================================================
# modelcoding 环境安装 / 自检（换机或首次使用时跑一次）
# 用法： .\setup.ps1
# 说明： 自动建 .venv 并装 requirements.txt；只做检查，不改其他文件。
#        SysML v2 Pilot 运行时（C:\sysmlcheck）需按 docs/experiment/04_环境与工具.md 准备。
# ============================================================
$ErrorActionPreference = "Continue"
$Here = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Here

function Get-BasePython {
    foreach ($c in @("python", "py", "python3")) {
        $cmd = Get-Command $c -ErrorAction SilentlyContinue
        if ($cmd) { return $cmd.Source }
    }
    return $null
}

Write-Host "=== 1. Python 与 .venv ===" -ForegroundColor Cyan
$VenvPy = Join-Path $Here ".venv\Scripts\python.exe"
if (-not (Test-Path $VenvPy)) {
    $base = Get-BasePython
    if (-not $base) {
        Write-Host "  未找到 python，请先安装 Python 3.10+" -ForegroundColor Red
        exit 1
    }
    & $base -m venv .venv
    if (-not (Test-Path $VenvPy)) { Write-Host "  创建 .venv 失败" -ForegroundColor Red; exit 1 }
}
& $VenvPy --version
& $VenvPy -m pip install --quiet -r requirements.txt
& $VenvPy -c "import pytest; print('  pytest', pytest.__version__)"
if ($LASTEXITCODE -ne 0) { Write-Host "  pytest 安装失败" -ForegroundColor Yellow }

Write-Host "=== 2. JDK 21 ===" -ForegroundColor Cyan
$JdkBin = "C:\Program Files\Eclipse Adoptium\jdk-21.0.10.7-hotspot\bin"
$Java = Join-Path $JdkBin "java.exe"
if (-not (Test-Path $Java)) { $Java = (Get-Command java -ErrorAction SilentlyContinue).Source }
if ($Java) { & $Java --version 2>&1 | Select-Object -First 1 }
else { Write-Host "  未找到 Java。validate-model.ps1 / render-model.ps1 需要 JDK 21。" -ForegroundColor Yellow }

Write-Host "=== 3. SysML v2 Pilot 运行时（C:\sysmlcheck） ===" -ForegroundColor Cyan
$Runtime = "C:\sysmlcheck"
if (Test-Path (Join-Path $Runtime "kernel\sysml\jupyter-sysml-kernel-0.63.1-all.jar")) {
    Write-Host "  kernel 就绪"
} else {
    Write-Host "  缺失。按 docs/experiment/04_环境与工具.md 第 2 节准备 $Runtime\kernel" -ForegroundColor Yellow
}

Write-Host "=== 4. 可选：代码图谱（GitNexus） ===" -ForegroundColor Cyan
$node = Get-Command node -ErrorAction SilentlyContinue
if ($node) {
    & node --version
    Write-Host "  需要 Node ^22.18.0 或 >=24.11.0（22.14 跑不了 gitnexus）；详见 instructions.md 第 6 节。"
} else {
    Write-Host "  未安装 Node；只有代码图谱研究需要，可忽略。" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "下一步： .\.venv\Scripts\python.exe tools\run_pipeline.py" -ForegroundColor Green
Write-Host "校验模型： .\validate-model.ps1 models\RoomBooking.sysml" -ForegroundColor Green
