#requires -Version 5.1
[CmdletBinding()]
param([string] $VaultPath, [switch] $Wizard, [switch] $Desktop, [switch] $Semantic)

$ErrorActionPreference = 'Stop'

function Select-VaultBridgeFolder {
    Add-Type -AssemblyName System.Windows.Forms
    $dialog = New-Object System.Windows.Forms.FolderBrowserDialog
    try {
        $dialog.Description = 'Choose an existing local Markdown vault for read-only access.'
        $dialog.ShowNewFolderButton = $false
        if ($dialog.ShowDialog() -eq 'OK') { return $dialog.SelectedPath }
    } finally {
        $dialog.Dispose()
    }
}

# Check disjoint destinations before writing even the bootstrap. Python owns
# storage identity, consent and all runtime access checks.
function Get-LocalFolder([string] $Path) {
    if ($Path -notmatch '^[a-z]:[\\/]' -or $Path -match '(^|[\\/])\.\.([\\/]|$)' -or
        -not [IO.Directory]::Exists($Path)) { throw 'folder' }
    $folder = [IO.DirectoryInfo]::new($Path)
    if (-not $folder.Parent -or [IO.DriveInfo]::new($folder.Root.Name).DriveType -ne 'Fixed') { throw 'drive' }
    for ($item = $folder; $item; $item = $item.Parent) {
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'redirect' }
    }
    return $folder.FullName.TrimEnd('\')
}

function Invoke-PrivateProgram([string] $Program, [string[]] $Arguments) {
    $info = [Diagnostics.ProcessStartInfo]::new()
    $info.FileName = $Program
    $info.WorkingDirectory = $root
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $Wizard.IsPresent
    $info.RedirectStandardOutput = $Wizard.IsPresent
    $info.RedirectStandardError = $Wizard.IsPresent
    # Fixed switches and absolute Windows file names without trailing slashes.
    $info.Arguments = ($Arguments | ForEach-Object { '"' + $_ + '"' }) -join ' '
    $info.EnvironmentVariables.Clear()
    foreach ($name in 'SystemRoot', 'WINDIR', 'ComSpec', 'PROCESSOR_ARCHITECTURE', 'NUMBER_OF_PROCESSORS') {
        $info.EnvironmentVariables[$name] = [Environment]::GetEnvironmentVariable($name)
    }
    $info.EnvironmentVariables['PATH'] = [Environment]::SystemDirectory
    foreach ($name in 'TEMP', 'TMP', 'USERPROFILE', 'LOCALAPPDATA', 'APPDATA') {
        $info.EnvironmentVariables[$name] = $root
    }
    $process = [Diagnostics.Process]::Start($info)
    try {
        if ($Wizard) {
            # Drain stderr independently. Only stdout carries setup progress.
            $process.BeginErrorReadLine()
            while ($null -ne ($line = $process.StandardOutput.ReadLine())) {
                if ($line -cmatch '^VB [a-z]+$') { Write-Host $line }
            }
        }
        $process.WaitForExit()
        if ($process.ExitCode -ne 0) { throw 'child' }
    } finally {
        $process.Dispose()
    }
}

try {
    $failure = 'Select the desktop profile in the VaultBridge installer.'
    if (($Desktop -and -not $Wizard) -or ($Semantic -and -not $Desktop)) { throw 'desktop wizard required' }
    $failure = 'Use 64-bit Windows PowerShell on Windows x64.'
    if (-not [Environment]::Is64BitProcess -or $env:PROCESSOR_ARCHITECTURE -ne 'AMD64') { throw 'architecture' }

    $failure = 'Select an existing folder on a local fixed drive, without junctions or links.'
    if (-not $PSBoundParameters.ContainsKey('VaultPath')) {
        if ($Wizard) { throw 'wizard requires a selection' }
        $VaultPath = Select-VaultBridgeFolder
        if (-not $VaultPath) { Write-Host 'Selection cancelled. Nothing installed.'; exit 1 }
    }
    $vault = Get-LocalFolder $VaultPath
    $local = Get-LocalFolder $env:LOCALAPPDATA
    $root = Join-Path $local 'VaultBridge'
    $failure = 'The vault and %LOCALAPPDATA%\VaultBridge must be separate.'
    foreach ($pair in @(@($root, $vault), @($vault, $root))) {
        if (($pair[0] + '\').StartsWith($pair[1] + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'overlap' }
    }

    $failure = 'Cannot create %LOCALAPPDATA%\VaultBridge. Check permissions or an existing installation. Nothing will be replaced.'
    if (Test-Path -LiteralPath $root) { throw 'occupied' }
    New-Item -ItemType Directory -Path $root | Out-Null
    Set-Content -LiteralPath (Join-Path $root 'QuickSetup.txt') -Encoding Ascii -Value @(
        'VaultBridge Windows Quick Setup. Only client.toml indicates completed verification.'
        'Close clients before removal. Preserve the separate vault and any unrelated files.'
    )
    if ($Wizard) {
        Copy-Item -LiteralPath (Join-Path $PSScriptRoot '..\..\docs\WINDOWS.md') -Destination $root
        Copy-Item -LiteralPath (Join-Path $PSScriptRoot '..\..\LICENSE') -Destination $root
    }
    $failure = 'Cannot download or verify uv 0.12.5. Check access to files.pythonhosted.org and retry with a fresh folder.'
    Write-Host 'Downloading and verifying uv 0.12.5 from PyPI...'
    $wheel = Join-Path $root 'uv.whl'
    $client = [Net.WebClient]::new()
    try {
        $client.DownloadFile('https://files.pythonhosted.org/packages/ce/f6/a9af9311c7f5640ca2bfcfdedb7aca37fa6d1d9f5c981fb50c5be02b7477/uv-0.12.5-py3-none-win_amd64.whl', $wheel)
    } finally {
        $client.Dispose()
    }
    if ((Get-FileHash -LiteralPath $wheel -Algorithm SHA256).Hash -ne
        '455c3e57602e2141e66e2f0bf685898c9c5e5a70377d14c9a71554a3baf3ddbf') { throw 'integrity' }
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $uv = Join-Path $root 'uv.exe'
    $zip = [IO.Compression.ZipFile]::OpenRead($wheel)
    try {
        $entry = $zip.GetEntry('uv-0.12.5.data/scripts/uv.exe')
        [IO.Compression.ZipFileExtensions]::ExtractToFile($entry, $uv)
    } finally {
        $zip.Dispose()
    }
    [IO.File]::Delete($wheel)

    if ($Wizard) { Write-Host 'VB python' }
    else { Write-Host 'Installing private CPython 3.12.13 to verify the selected folder...' }
    $failure = 'Python download failed. Check access to GitHub releases and available disk space.'
    Invoke-PrivateProgram $uv @('--no-config', '--no-cache', 'python', 'install', '3.12.13',
        '--install-dir', 'runtime', '--no-bin', '--no-registry')
    $python = Join-Path $root 'runtime\cpython-3.12.13-windows-x86_64-none\python.exe'
    $failure = 'Setup incomplete. Check the message above and the Windows runtime prerequisites. See docs/WINDOWS.md for safe retry.'
    if ($Wizard) { $failure = 'Cannot start private Python. Check the x64 Visual C++ runtime and disk space.' }
    $mode = if ($Semantic) { '--setup-semantic' }
            elseif ($Desktop) { '--setup-desktop' }
            elseif ($Wizard) { '--setup-wizard' }
            else { '--setup' }
    Invoke-PrivateProgram $python @('-I', '-S', '-B', '-X', 'utf8', (Join-Path $PSScriptRoot 'quick_setup.py'), $mode, $vault)
} catch {
    if ($Wizard) { Write-Host "VB failure: $failure" } else { [Console]::Error.WriteLine($failure) }
    exit 1
}
