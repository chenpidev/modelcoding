# 启动集成后的 GitNexus（模型追溯层）服务。
# 用法： .\integrations\gitnexus\run.ps1 [-Port 4747] [-Node <node.exe>]
# 说明：需要 Node ^22.18.0 或 >=24.11.0（22.14 跑不了 GitNexus CLI）。
param(
    [int]$Port = 4747,
    [string]$GitNexusRoot = "",
    [string]$Node = ""
)

$ErrorActionPreference = "Stop"
if ([string]::IsNullOrWhiteSpace($GitNexusRoot)) {
    $GitNexusRoot = Join-Path $PSScriptRoot "..\..\third_party\GitNexus"
}
$GitNexusRoot = (Resolve-Path $GitNexusRoot).Path
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$cli = Join-Path $GitNexusRoot "gitnexus\dist\cli\index.js"
if (-not (Test-Path $cli)) {
    throw "未找到构建产物 $cli。先按 integrations/gitnexus/README.md 跑 npm ci + npm run build:web。"
}

function Test-NodeOk([string]$exe) {
    try {
        $v = (& $exe --version 2>$null)
        if (-not $v) { return $false }
        $ver = [version]($v.Trim().TrimStart("v"))
        return (($ver -ge [version]"22.18.0" -and $ver -lt [version]"23.0.0") -or ($ver -ge [version]"24.11.0"))
    } catch { return $false }
}

if ([string]::IsNullOrWhiteSpace($Node)) {
    if (Test-NodeOk "node") {
        $Node = "node"
    } else {
        $portable = Join-Path $env:TEMP "node22\node-v22.18.0-win-x64\node.exe"
        if (Test-Path $portable) {
            $Node = $portable
        } else {
            $Node = "node"
            Write-Warning "Node 版本可能过低：GitNexus 需要 ^22.18.0 或 >=24.11.0。可用 -Node 指定 node.exe。"
        }
    }
}

Push-Location $RepoRoot
try {
    if (-not (Test-Path (Join-Path $RepoRoot ".gitnexus"))) {
        Write-Host "首次使用：索引本仓库（约 3 分钟）..."
        & $Node $cli analyze --index-only --no-stats .
    }
    Write-Host ""
    Write-Host "GitNexus 模型追溯层 -> http://localhost:$Port  （选 modelcoding -> 顶部「追溯链」）" -ForegroundColor Cyan
    Write-Host ""
    & $Node $cli serve --port $Port
} finally {
    Pop-Location
}
