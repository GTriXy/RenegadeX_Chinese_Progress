#!/bin/sh
set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
if ! command -v python3 >/dev/null 2>&1; then
    printf '请先安装 Python 3.11 或更新版本。\n' >&2
    exit 1
fi
if [ "$#" -eq 0 ]; then
    if [ -f "$PWD/Binaries/Win64/UDK.exe" ]; then
        set -- "$PWD"
    elif [ -f "$HOME/renegade_x/Binaries/Win64/UDK.exe" ]; then
        set -- "$HOME/renegade_x"
    else
        printf '请输入 Renegade X 游戏根目录：\n> '
        IFS= read -r game_root
        set -- "$game_root"
    fi
fi
exec python3 "$SCRIPT_DIR/install.py" "$@"
