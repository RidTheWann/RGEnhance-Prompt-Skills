#requires -Version 5.1
[CmdletBinding()]
param(
    [ValidateSet('both', 'codex', 'claude')][string] $Client = 'both',
    [ValidateNotNullOrEmpty()][string] $Project = $HOME,
    [ValidateNotNullOrEmpty()][string] $Skill,
    [switch] $Check
)
$ErrorActionPreference = 'Stop'
$root = Get-Item -LiteralPath $Project -Force
if (-not $root.PSIsContainer -or $root.PSProvider.Name -ne 'FileSystem') {
    throw 'Choose an existing project directory.'
}

function Test-SkillDirectory([string] $Path) {
    if (-not (Test-Path -LiteralPath $Path)) { return $false }
    $item = Get-Item -LiteralPath $Path -Force
    if (-not $item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw "Expected a real directory at $Path"
    }
    return $true
}

function Get-SkillInventory([string] $Folder, [string] $Prefix = '') {
    foreach ($item in Get-ChildItem -LiteralPath $Folder -Force) {
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw "Unexpected link at $($item.FullName)"
        }
        if ($item.PSIsContainer) {
            if ($item.Name -ne '__pycache__') {
                Get-SkillInventory $item.FullName ($Prefix + $item.Name + '/')
            }
        } else {
            $hash = (Get-FileHash -LiteralPath $item.FullName -Algorithm SHA256).Hash
            $Prefix + $item.Name + ' ' + $hash
        }
    }
}

$manifest = Get-Content -LiteralPath (Join-Path $PSScriptRoot '.claude-plugin/plugin.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$clients = @{ codex = '.agents'; claude = '.claude' }
$pending = @()
$matched = $false
$hasDifferences = $false
$null = Test-SkillDirectory (Join-Path $PSScriptRoot 'skills')
foreach ($relative in $manifest.skills) {
    if ($relative -cnotmatch '^\./skills/(prompt-[a-z0-9-]+|roblox-[a-z0-9-]+)$') { throw 'Invalid skill path.' }
    $name = $Matches[1]
    if ($Skill -and $Skill -cne $name) { continue }
    $matched = $true
    $source = Join-Path $PSScriptRoot $relative
    if (-not (Test-SkillDirectory $source) -or -not (Test-Path -LiteralPath (Join-Path $source 'SKILL.md') -PathType Leaf)) {
        throw "Missing skill at $source"
    }
    $inventory = @(Get-SkillInventory $source | Sort-Object)
    foreach ($id in $clients.Keys) {
        if ($Client -ne 'both' -and $id -ne $Client) { continue }
        $baseDir = Join-Path $root.FullName $clients[$id]
        $parent = Join-Path $baseDir 'skills'
        $dest = Join-Path $parent $name
        $null = Test-SkillDirectory $baseDir
        $null = Test-SkillDirectory $parent
        if (Test-SkillDirectory $dest) {
            $current = @(Get-SkillInventory $dest | Sort-Object)
            if (Compare-Object -ReferenceObject $inventory -DifferenceObject $current -CaseSensitive) {
                if (-not $Check) { throw "Back up or move the existing skill first: $dest" }
                $hasDifferences = $true
                Write-Output "Different: $dest"
            } else {
                Write-Output "Already installed: $dest"
            }
        } elseif ($Check) {
            $hasDifferences = $true
            Write-Output "Missing: $dest"
        } else {
            $pending += @{ Source = $source; Destination = $dest; Inventory = $inventory }
        }
    }
}
if (-not $matched) { throw 'Unknown skill.' }
if ($Check) {
    if ($hasDifferences) { exit 1 }
    exit 0
}
foreach ($entry in $pending) {
    foreach ($record in $entry.Inventory) {
        $path = $record.Substring(0, $record.LastIndexOf(' '))
        $target = Join-Path $entry.Destination $path
        $null = [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($target))
        [IO.File]::Copy((Join-Path $entry.Source $path), $target, $false)
    }
    Write-Output "Installed: $($entry.Destination)"
}
