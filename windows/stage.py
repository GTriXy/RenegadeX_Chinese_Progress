"""Prepare Inno Setup build inputs from the checked-out Git LFS files."""
import argparse
from pathlib import Path
import shutil
import sys
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from install import package_files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('python_zip', type=Path)
    parser.add_argument('chinese_language', type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True)
    for name in ('install.py', 'LICENSE', 'README.txt'):
        shutil.copyfile(ROOT/name, output/name)
    for name in ('installer.iss', 'runner.py'):
        shutil.copyfile(ROOT/'windows'/name, output/name)
    shutil.copyfile(args.chinese_language, output/'ChineseSimplified.isl')
    runtime = output/'runtime'
    with ZipFile(args.python_zip) as bundle:
        bundle.extractall(runtime)
    config, = runtime.glob('python*._pth')
    with config.open('a', encoding='utf-8') as stream:
        stream.write('\n..\n')
    with ZipFile(output/'bundle.zip', 'w', compression=ZIP_DEFLATED, compresslevel=6) as bundle:
        for name in ('FILES.txt', 'SHA256SUMS.txt', 'config_translations.json', 'HARMONYOS_SANS_LICENSE.txt'):
            bundle.write(ROOT/name, name)
        for relative, path, _ in package_files(ROOT):
            bundle.write(path,'payload/'+relative)


if __name__ == '__main__':
    main()
