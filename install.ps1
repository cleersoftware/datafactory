# Installs Cleer Lab on Windows: downloads the app and adds it to the Start menu and the desktop.
#
#   irm https://raw.githubusercontent.com/cleersoftware/cleer-lab/main/install.ps1 | iex
#
# No administrator rights needed. Run it again to update.
# Your datasets are kept in "Cleer Lab" in your user folder.
# To remove the app:  $env:CLEERLAB_UNINSTALL = 1; irm <same link> | iex

function Install-CleerLab {
    $ErrorActionPreference = 'Stop'
    $ProgressPreference = 'SilentlyContinue'    # the progress bar makes downloads many times slower in Windows PowerShell
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

    $repo = if ($env:CLEERLAB_REPO) { $env:CLEERLAB_REPO } else { 'cleersoftware/cleer-lab' }
    $from = if ($env:CLEERLAB_DOWNLOADS) { $env:CLEERLAB_DOWNLOADS } else { "https://github.com/$repo/releases/latest/download" }
    $programs = Join-Path $env:LOCALAPPDATA 'Programs'
    $target = Join-Path $programs 'Cleer Lab'
    $exe = Join-Path $target 'CleerLab.exe'
    $links = @([Environment]::GetFolderPath('Programs'), [Environment]::GetFolderPath('Desktop')) |
        Where-Object { $_ } | ForEach-Object { Join-Path $_ 'Cleer Lab.lnk' }

    if (Get-Process -Name CleerLab -ErrorAction SilentlyContinue) {
        Write-Host 'Cleer Lab is open. Close it and run this again.'
        return
    }
    if ($env:CLEERLAB_UNINSTALL) {
        Remove-Item Env:CLEERLAB_UNINSTALL
        @($target) + $links | Where-Object { Test-Path -LiteralPath $_ } | ForEach-Object { Remove-Item -LiteralPath $_ -Recurse -Force }
        Write-Host "Cleer Lab is removed. Your datasets are still in the Cleer Lab folder in $HOME."
        return
    }

    $work = Join-Path ([IO.Path]::GetTempPath()) ('cleerlab-' + [guid]::NewGuid())
    New-Item -ItemType Directory -Path $work | Out-Null
    try {
        Write-Host 'Downloading Cleer Lab. This can take a minute...'
        $zip = Join-Path $work 'CleerLab.zip'
        try { Invoke-WebRequest -UseBasicParsing -Uri "$from/CleerLab-windows.zip" -OutFile $zip }
        catch { Write-Host "Not installed: could not download $from/CleerLab-windows.zip"; return }
        Expand-Archive -LiteralPath $zip -DestinationPath $work
        $new = Join-Path $work 'CleerLab'
        if (-not (Test-Path -LiteralPath (Join-Path $new 'CleerLab.exe'))) { Write-Host "Not installed: the download doesn't contain the app."; return }
        New-Item -ItemType Directory -Force -Path $programs | Out-Null
        if (Test-Path -LiteralPath $target) { Remove-Item -LiteralPath $target -Recurse -Force }
        Move-Item -LiteralPath $new -Destination $target

        $shell = New-Object -ComObject WScript.Shell
        foreach ($link in $links) {
            $shortcut = $shell.CreateShortcut($link)
            $shortcut.TargetPath = $exe
            $shortcut.WorkingDirectory = $target
            $shortcut.Description = 'Make realistic warehouse data'
            $shortcut.Save()
        }
        Write-Host 'Installed. Cleer Lab is on your desktop and in the Start menu.'
        if (-not $env:CLEERLAB_NO_OPEN) { Start-Process -FilePath $exe }
    }
    finally { Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue }
}

Install-CleerLab
