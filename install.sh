#!/bin/sh
# Installs Data factory on macOS or Linux: downloads the app, puts it with your other apps, adds an icon.
#
#   curl -fsSL https://raw.githubusercontent.com/cleersoftware/datafactory/main/install.sh | sh
#
# Run it again to update. Your datasets are kept in "Data factory" in your home folder.
# To remove the app:  curl -fsSL <same link> | sh -s -- --uninstall
set -eu

REPO="${DATAFACTORY_REPO:-cleersoftware/datafactory}"
FROM="${DATAFACTORY_DOWNLOADS:-https://github.com/$REPO/releases/latest/download}"

say() { printf '%s\n' "$*"; }
stop() { printf 'Not installed: %s\n' "$*" >&2; exit 1; }

# Everything is in a function, so a download that breaks off halfway runs nothing.
main() {
    [ "$(id -u)" -ne 0 ] || [ -n "${DATAFACTORY_AS_ROOT:-}" ] || stop "run this as yourself, without sudo."
    system=$(uname -s)
    case "$system" in
        Darwin)
            # An Intel Terminal on an Apple Silicon Mac says x86_64, so ask the hardware.
            if [ "$(sysctl -n hw.optional.arm64 2>/dev/null || echo 0)" = 1 ]; then file=DataFactory-macos-arm64.zip; else file=DataFactory-macos-intel.zip; fi
            apps=/Applications
            { [ -w "$apps" ] && [ ! -d "$HOME/Applications/Data factory.app" ]; } || apps="$HOME/Applications"
            target="$apps/Data factory.app" ;;
        Linux)
            [ "$(uname -m)" = x86_64 ] || stop "there is no ready-made app for $(uname -m) yet. The README shows how to run it with Python."
            file=DataFactory-linux.tar.gz
            data="${XDG_DATA_HOME:-$HOME/.local/share}"
            target="$data/datafactory"
            entry="$data/applications/datafactory.desktop" ;;
        *) stop "this script is for macOS and Linux. On Windows, use install.ps1." ;;
    esac

    if [ "${1:-}" = --uninstall ]; then
        rm -rf "$target"
        [ "$system" = Darwin ] || rm -f "$entry" "$HOME/.local/bin/datafactory"
        say "Data factory is removed. Your datasets are still in \"$HOME/Data factory\". Delete that folder if you don't need them."
        return
    fi

    command -v curl >/dev/null || stop "curl is missing."
    if pgrep -f "$target/" >/dev/null 2>&1; then stop "Data factory is open. Close it and run this again."; fi
    work=$(mktemp -d)
    trap 'rm -rf "$work"' EXIT
    trap 'exit 1' INT TERM
    say "Downloading Data factory..."
    curl -fL --progress-bar -o "$work/$file" "$FROM/$file" || stop "could not download $FROM/$file"

    mkdir "$work/new"
    if [ "$system" = Darwin ]; then
        ditto -x -k "$work/$file" "$work/new" || stop "the download is damaged. Try again."
        [ -d "$work/new/DataFactory.app" ] || stop "the download doesn't contain the app."
        mkdir -p "$apps"
        rm -rf "$target"
        mv "$work/new/DataFactory.app" "$target"
        say "Installed in $apps. Find Data factory in Launchpad or Spotlight."
        [ -n "${DATAFACTORY_NO_OPEN:-}" ] || open "$target"
    else
        tar -xzf "$work/$file" -C "$work/new" || stop "the download is damaged. Try again."
        [ -x "$work/new/DataFactory/DataFactory" ] || stop "the download doesn't contain the app."
        mkdir -p "$data/applications" "$HOME/.local/bin"
        rm -rf "$target"
        mv "$work/new/DataFactory" "$target"
        ln -sf "$target/DataFactory" "$HOME/.local/bin/datafactory"
        cat > "$entry" <<ENTRY
[Desktop Entry]
Type=Application
Name=Data factory
Comment=Make realistic warehouse data
Exec="$target/DataFactory"
Icon=$target/_internal/static/icons/icon_512x512.png
Terminal=false
Categories=Development;Education;
ENTRY
        update-desktop-database "$data/applications" >/dev/null 2>&1 || true
        say "Installed. Find Data factory in your app menu, or type datafactory."
    fi
}

main "$@"
