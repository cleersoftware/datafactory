#!/bin/sh
# Installs Cleer Lab on macOS or Linux: downloads the app, puts it with your other apps, adds an icon.
#
#   curl -fsSL https://raw.githubusercontent.com/cleersoftware/cleer-lab/main/install.sh | sh
#
# Run it again to update. Your datasets are kept in "Cleer Lab" in your home folder.
# To remove the app:  curl -fsSL <same link> | sh -s -- --uninstall
set -eu

REPO="${CLEERLAB_REPO:-cleersoftware/cleer-lab}"
FROM="${CLEERLAB_DOWNLOADS:-https://github.com/$REPO/releases/latest/download}"

say() { printf '%s\n' "$*"; }
stop() { printf 'Not installed: %s\n' "$*" >&2; exit 1; }

# Everything is in a function, so a download that breaks off halfway runs nothing.
main() {
    [ "$(id -u)" -ne 0 ] || [ -n "${CLEERLAB_AS_ROOT:-}" ] || stop "run this as yourself, without sudo."
    system=$(uname -s)
    case "$system" in
        Darwin)
            # An Intel Terminal on an Apple Silicon Mac says x86_64, so ask the hardware.
            if [ "$(sysctl -n hw.optional.arm64 2>/dev/null || echo 0)" = 1 ]; then file=CleerLab-macos-arm64.zip; else file=CleerLab-macos-intel.zip; fi
            apps=/Applications
            { [ -w "$apps" ] && [ ! -d "$HOME/Applications/Cleer Lab.app" ]; } || apps="$HOME/Applications"
            target="$apps/Cleer Lab.app" ;;
        Linux)
            [ "$(uname -m)" = x86_64 ] || stop "there is no ready-made app for $(uname -m) yet. The README shows how to run it with Python."
            file=CleerLab-linux.tar.gz
            data="${XDG_DATA_HOME:-$HOME/.local/share}"
            target="$data/cleer-lab"
            entry="$data/applications/cleer-lab.desktop" ;;
        *) stop "this script is for macOS and Linux. On Windows, use install.ps1." ;;
    esac

    if [ "${1:-}" = --uninstall ]; then
        rm -rf "$target"
        [ "$system" = Darwin ] || rm -f "$entry" "$HOME/.local/bin/cleer-lab"
        say "Cleer Lab is removed. Your datasets are still in \"$HOME/Cleer Lab\". Delete that folder if you don't need them."
        return
    fi

    command -v curl >/dev/null || stop "curl is missing."
    if pgrep -f "$target/" >/dev/null 2>&1; then stop "Cleer Lab is open. Close it and run this again."; fi
    work=$(mktemp -d)
    trap 'rm -rf "$work"' EXIT
    trap 'exit 1' INT TERM
    say "Downloading Cleer Lab..."
    curl -fL --progress-bar -o "$work/$file" "$FROM/$file" || stop "could not download $FROM/$file"

    mkdir "$work/new"
    if [ "$system" = Darwin ]; then
        ditto -x -k "$work/$file" "$work/new" || stop "the download is damaged. Try again."
        [ -d "$work/new/CleerLab.app" ] || stop "the download doesn't contain the app."
        mkdir -p "$apps"
        rm -rf "$target"
        mv "$work/new/CleerLab.app" "$target"
        say "Installed in $apps. Find Cleer Lab in Launchpad or Spotlight."
        [ -n "${CLEERLAB_NO_OPEN:-}" ] || open "$target"
    else
        tar -xzf "$work/$file" -C "$work/new" || stop "the download is damaged. Try again."
        [ -x "$work/new/CleerLab/CleerLab" ] || stop "the download doesn't contain the app."
        mkdir -p "$data/applications" "$HOME/.local/bin"
        rm -rf "$target"
        mv "$work/new/CleerLab" "$target"
        ln -sf "$target/CleerLab" "$HOME/.local/bin/cleer-lab"
        cat > "$entry" <<ENTRY
[Desktop Entry]
Type=Application
Name=Cleer Lab
Comment=Make realistic warehouse data
Exec="$target/CleerLab"
Icon=$target/_internal/static/icons/icon_512x512.png
Terminal=false
Categories=Development;Education;
ENTRY
        update-desktop-database "$data/applications" >/dev/null 2>&1 || true
        say "Installed. Find Cleer Lab in your app menu, or type cleer-lab."
    fi
}

main "$@"
