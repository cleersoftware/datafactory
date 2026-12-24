# Installs Data factory on Windows: downloads the app and adds it to the Start menu and the desktop.
#
#   irm https://raw.githubusercontent.com/cleersoftware/datafactory/main/install.ps1 | iex
#
# No administrator rights needed. Run it again to update.
# Your datasets are kept in "Data factory" in your user folder.
# To remove the app:  $env:DATAFACTORY_UNINSTALL = 1; irm <same link> | iex

function Install-DataFactory {
    $ErrorActionPreference = 'Stop'
    $ProgressPreference = 'SilentlyContinue'    # the progress bar makes downloads many times slower in Windows PowerShell
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

    $repo = if ($env:DATAFACTORY_REPO) { $env:DATAFACTORY_REPO } else { 'cleersoftware/datafactory' }
    $from = if ($env:DATAFACTORY_DOWNLOADS) { $env:DATAFACTORY_DOWNLOADS } else { "https://github.com/$repo/releases/latest/download" }
    $programs = Join-Path $env:LOCALAPPDATA 'Programs'
    $target = Join-Path $programs 'Data factory'
    $exe = Join-Path $target 'DataFactory.exe'
    $links = @([Environment]::GetFolderPath('Programs'), [Environment]::GetFolderPath('Desktop')) |
        Where-Object { $_ } | ForEach-Object { Join-Path $_ 'Data factory.lnk' }

    if (Get-Process -Name DataFactory -ErrorAction SilentlyContinue) {
        Write-Host 'Data factory is open. Close it and run this again.'
        return
    }
    if ($env:DATAFACTORY_UNINSTALL) {
        Remove-Item Env:DATAFACTORY_UNINSTALL
        @($target) + $links | Where-Object { Test-Path -LiteralPath $_ } | ForEach-Object { Remove-Item -LiteralPath $_ -Recurse -Force }
        Write-Host "Data factory is removed. Your datasets are still in the Data factory folder in $HOME."
        return
    }

    $work = Join-Path ([IO.Path]::GetTempPath()) ('datafactory-' + [guid]::NewGuid())
    New-Item -ItemType Directory -Path $work | Out-Null
    try {
        Write-Host 'Downloading Data factory. This can take a minute...'
        $zip = Join-Path $work 'DataFactory.zip'
        try { Invoke-WebRequest -UseBasicParsing -Uri "$from/DataFactory-windows.zip" -OutFile $zip }
        catch { Write-Host "Not installed: could not download $from/DataFactory-windows.zip"; return }
        Expand-Archive -LiteralPath $zip -DestinationPath $work
        $new = Join-Path $work 'DataFactory'
        if (-not (Test-Path -LiteralPath (Join-Path $new 'DataFactory.exe'))) { Write-Host "Not installed: the download doesn't contain the app."; return }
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
        Write-Host 'Installed. Data factory is on your desktop and in the Start menu.'
        if (-not $env:DATAFACTORY_NO_OPEN) { Start-Process -FilePath $exe }
    }
    finally { Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue }
}

Install-DataFactory
