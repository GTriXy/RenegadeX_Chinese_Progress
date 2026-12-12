"""Run the shared installer with the runtime bundled in the wizard."""
from contextlib import redirect_stderr, redirect_stdout
import csv
import os
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

import install


def main():
    mode, game, log = sys.argv[1:]
    root = Path(__file__).resolve().parent
    with Path(log).open('w', encoding='utf-8') as output:
        with redirect_stdout(output), redirect_stderr(output):
            try:
                tasklist = Path(os.environ['SystemRoot'])/'System32/tasklist.exe'
                active = subprocess.check_output(
                    [str(tasklist), '/FI', 'IMAGENAME eq UDK.exe', '/FO', 'CSV', '/NH'],
                    creationflags=subprocess.CREATE_NO_WINDOW,
                )
                if any(row and row[0].casefold() == 'udk.exe'
                       for row in csv.reader(active.decode('ascii', errors='replace').splitlines())):
                    print('请先关闭 Renegade X，再重新安装或还原。')
                    return 1
                if mode == 'install':
                    with ZipFile(root/'bundle.zip') as bundle:
                        bundle.extractall(root)
                args = [game, '--restore'] if mode == 'restore' else [game]
                return install.main(args, root)
            except (OSError, ValueError, subprocess.CalledProcessError) as exc:
                print(f'操作未完成：{exc}')
                return 1


if __name__ == '__main__':
    raise SystemExit(main())
