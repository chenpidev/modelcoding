# 把 overlay/ 里的改动覆盖进 GitNexus 快照（third_party/GitNexus）。
# 用法： .\integrations\gitnexus\apply.ps1
param(
    [string]$GitNexusRoot = ""
)

$ErrorActionPreference = "Stop"
if ([string]::IsNullOrWhiteSpace($GitNexusRoot)) {
    $GitNexusRoot = Join-Path $PSScriptRoot "..\..\third_party\GitNexus"
}
$GitNexusRoot = (Resolve-Path $GitNexusRoot).Path
if (-not (Test-Path (Join-Path $GitNexusRoot "gitnexus\package.json"))) {
    throw "找不到 GitNexus 快照（$GitNexusRoot\gitnexus\package.json）。先按 third_party/README.md 取回源码。"
}

$overlay = Join-Path $PSScriptRoot "overlay"
$count = 0
Get-ChildItem $overlay -Recurse -File | ForEach-Object {
    $rel = $_.FullName.Substring($overlay.Length + 1)
    $dst = Join-Path $GitNexusRoot $rel
    New-Item -ItemType Directory -Force -Path (Split-Path $dst -Parent) | Out-Null
    Copy-Item $_.FullName $dst -Force
    $count++
}
Write-Host "已把 $count 个 overlay 文件覆盖到 $GitNexusRoot"
Write-Host "下一步：安装依赖并构建（见 integrations/gitnexus/README.md）"
