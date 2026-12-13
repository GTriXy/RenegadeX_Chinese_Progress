#!/usr/bin/env python3
"""Install or restore the Renegade X 1.2.1109 Chinese localization."""
import argparse
import codecs
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
BACKUP = '.rx-zh-backup'
LOCK = '.rx-zh-install-lock'
MENU_SECTIONS = {
    'renx_game.rx_gfxfrontend_skirmish',
    'renx_game.rx_gfxfrontend_settings',
}


def sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def local_path(root, relative):
    path = PurePosixPath(relative)
    if path.is_absolute() or '..' in path.parts or '\\' in relative or ':' in relative:
        raise ValueError(f'路径无效：{relative}')
    target = root.joinpath(*path.parts)
    if target.is_symlink() or not target.resolve().is_relative_to(root):
        raise ValueError(f'路径无效：{relative}')
    return target


def decode_config(raw):
    if raw.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return raw.decode('utf-16')
    try:
        return raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        return raw.decode('cp1252')


def patch_config(raw, edits, *, menu):
    text = decode_config(raw)
    lines = []
    section = ''
    for line in text.splitlines(keepends=True):
        body = line.rstrip('\r\n')
        ending = line[len(body):]
        stripped = body.strip()
        if stripped.startswith('[') and stripped.endswith(']'):
            section = stripped[1:-1].casefold()
        field, equals, value = body.partition('=')
        key = field.strip().strip('+')
        if equals and menu and section in MENU_SECTIONS and key in edits:
            row = edits[key]
            attributes = dict(re.findall(r'\b(\w+)\s*=\s*"([^"]*)"', value))
            label = row['entries'].get(attributes.get(row['identity']))
            if label is not None:
                pattern = r'(\b'+re.escape(row['field'])+r'\s*=\s*")[^"]*(")'
                value = re.sub(pattern, lambda match: match[1]+label+match[2], value, count=1)
        elif equals and not menu and section == edits['section'].casefold() and key in edits['entries']:
            label = edits['entries'][key]
            if value == label['original']:
                value = label['localized']
        lines.append(field+equals+value+ending)
    updated = ''.join(lines)
    return codecs.BOM_UTF16_LE+updated.encode('utf-16-le') if updated != text else raw


def select_chinese(raw):
    text = decode_config(raw)
    section = re.compile(r'(?im)^\[Engine\.Engine\][ \t]*(?:\r?\n)([^\[]*?)(?=^\[|\Z)')
    language = re.compile(r'(?im)^([ \t]*Language[ \t]*=[ \t]*)[^\s;]+')
    match = section.search(text)
    if match is None:
        raise ValueError('引擎配置中找不到 [Engine.Engine]。')
    body = match[1]
    localized, count = language.subn(lambda entry: entry[1]+'CHN', body)
    if count == 0:
        ending = '\r\n' if '\r\n' in match[0] else '\n'
        localized = 'Language=CHN'+ending+body
    if localized == body:
        return raw
    result = text[:match.start(1)] + localized + text[match.end(1):]
    if raw.startswith(codecs.BOM_UTF16_LE):
        return codecs.BOM_UTF16_LE+result.encode('utf-16-le')
    if raw.startswith(codecs.BOM_UTF16_BE):
        return codecs.BOM_UTF16_BE+result.encode('utf-16-be')
    if raw.startswith(codecs.BOM_UTF8):
        return result.encode('utf-8-sig')
    try:
        raw.decode('utf-8')
    except UnicodeDecodeError:
        return result.encode('cp1252')
    return result.encode('utf-8')


def game_version(game):
    exe = local_path(game, 'Binaries/Win64/UDK.exe')
    script = local_path(game, 'UDKGame/CookedPC/RenX_Game.u')
    config = local_path(game, 'UDKGame/Config/DefaultRenegadeX.ini')
    if not (exe.is_file() and script.is_file() and config.is_file()):
        raise ValueError('请选择包含 Binaries 和 UDKGame 的 Renegade X 游戏目录。')
    if not re.search(r'(?m)^\s*GameVersionNumber\s*=\s*18038\s*$', decode_config(config.read_bytes())):
        raise ValueError('本安装包只支持 Renegade X 1.2.1109（Patch 18038）。')


def package_files(root):
    expected = {}
    for line in (root/'SHA256SUMS.txt').read_text(encoding='utf-8').splitlines():
        digest, relative = line.split('  payload/', 1)
        expected[relative] = digest
    files = (root/'FILES.txt').read_text(encoding='utf-8').splitlines()
    if len(files) != len(set(files)) or set(expected) != set(files):
        raise ValueError('安装清单与校验清单不一致。')
    for relative in files:
        path = local_path(root, 'payload/'+relative)
        if not path.is_file() or sha256(path) != expected[relative]:
            raise ValueError(f'安装文件校验失败：{relative}。请下载 Release 附件，或用 Git LFS 获取实际文件。')
        yield relative, path, expected[relative]


def config_files(game, root):
    edits = json.loads((root/'config_translations.json').read_text(encoding='utf-8'))
    config = local_path(game, 'UDKGame/Config')
    files = {p.name.casefold(): p.name for p in config.iterdir() if p.is_file()}
    if os.name == 'nt':
        for name in ('defaultengine.ini', 'udkengine.ini'):
            if name in files:
                relative = 'UDKGame/Config/'+files[name]
                raw = local_path(game, relative).read_bytes()
                yield relative, raw, select_chinese(raw)
    for name in ('defaultmenu.ini', 'udkmenu.ini'):
        if name in files:
            relative = 'UDKGame/Config/'+files[name]
            raw = local_path(game, relative).read_bytes()
            yield relative, raw, patch_config(raw, edits['menu'], menu=True)
    for name, rules in edits['maps'].items():
        installed = files.get(name.casefold())
        if installed is not None:
            relative = 'UDKGame/Config/'+installed
            raw = local_path(game, relative).read_bytes()
            yield relative, raw, patch_config(raw, rules, menu=False)


def digest_or_none(path):
    return sha256(path) if path.is_file() else None


def preserve_file(source, destination):
    with tempfile.NamedTemporaryFile(dir=destination.parent, prefix='.rx-zh-', delete=False) as stream:
        temp = Path(stream.name)
    try:
        shutil.copy2(source, temp)
        os.replace(temp, destination)
    finally:
        temp.unlink(missing_ok=True)


def restore_files(game, backup, records):
    for row in records:
        relative, before = row['path'], row['before']
        target = local_path(game, relative)
        if before is None:
            target.unlink(missing_ok=True)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            preserve_file(local_path(backup, relative), target)
        if digest_or_none(target) != before:
            raise ValueError(f'还原后校验失败：{relative}')


def backup_records(backup):
    if not (backup/'manifest.json').is_file():
        raise ValueError('找不到有效的汉化备份清单。')
    records = json.loads((backup/'manifest.json').read_text(encoding='utf-8'))
    seen = set()
    for row in records:
        relative = row['path']
        key = relative.casefold()
        if key in seen:
            raise ValueError(f'备份清单包含重复路径：{relative}')
        seen.add(key)
        original = local_path(backup, relative)
        if row['before'] is not None and digest_or_none(original) != row['before']:
            raise ValueError(f'备份校验失败：{relative}')
    return records


def restore(game):
    backup = local_path(game, BACKUP)
    records = backup_records(backup)
    for row in records:
        relative = row['path']
        target = local_path(game, relative)
        if target.suffix.lower() != '.ini' and digest_or_none(target) not in (row['before'], row['after']):
            raise ValueError(f'安装后文件被修改：{relative}')
    restore_files(game, backup, records)
    shutil.rmtree(backup)
    print('已恢复安装前的文件。')


def install(game, root):
    backup = local_path(game, BACKUP)
    inputs = list(package_files(root))
    configs = list(config_files(game, root))
    previous = backup_records(backup) if backup.exists() else []
    originals = {row['path'].casefold(): row.copy() for row in previous}
    print('正在校验并备份文件，请稍候。', flush=True)
    stage = Path(tempfile.mkdtemp(prefix='.rx-zh-stage-', dir=game))
    rollback = stage/'rollback'
    added = []
    touched = []
    keep_stage = False
    try:
        records = []

        def prepare(relative, source, before, after):
            key = relative.casefold()
            prior = originals.get(key)
            if prior:
                # Keep the first installation's original; restore must recognize
                # even a file that already matches the new package.
                relative = prior['path']
                prior['after'] = after
            if before == after:
                return
            output = stage/'install'/relative
            output.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(source, bytes):
                output.write_bytes(source)
                shutil.copymode(local_path(game, relative), output)
            else:
                shutil.copy2(source, output)
            if sha256(output) != after:
                raise ValueError(f'待安装文件校验失败：{relative}')
            record = {'path': relative, 'before': before, 'after': after}
            records.append(record)
            if prior is None:
                originals[key] = record.copy()
                added.append(record)

        for relative, source, after in inputs:
            prepare(relative, source, digest_or_none(local_path(game, relative)), after)
        for relative, before, after in configs:
            prepare(relative, after, hashlib.sha256(before).hexdigest(), hashlib.sha256(after).hexdigest())
        if not records and list(originals.values()) == previous:
            print('当前汉化已安装。')
            return
        for row in records:
            relative, before = row['path'], row['before']
            target = local_path(game, relative)
            if digest_or_none(target) != before:
                raise ValueError(f'安装前文件发生变化：{relative}')
            if before is not None:
                snapshot = rollback/relative
                snapshot.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(target, snapshot)
                if sha256(snapshot) != before:
                    raise ValueError(f'备份校验失败：{relative}')

        backup.mkdir(exist_ok=True)
        copied = []
        try:
            for row in added:
                if row['before'] is not None:
                    snapshot = local_path(backup, row['path'])
                    if snapshot.exists():
                        raise ValueError(f'发现未登记的备份文件：{row["path"]}')
                    snapshot.parent.mkdir(parents=True, exist_ok=True)
                    preserve_file(rollback/row['path'], snapshot)
                    copied.append(snapshot)
                    if sha256(snapshot) != row['before']:
                        raise ValueError(f'备份校验失败：{row["path"]}')
            for row in records:
                relative = row['path']
                target = local_path(game, relative)
                if digest_or_none(target) != row['before']:
                    raise ValueError(f'安装前文件发生变化：{relative}')
                target.parent.mkdir(parents=True, exist_ok=True)
                os.replace(stage/'install'/relative, target)
                touched.append(row)
                if sha256(target) != row['after']:
                    raise ValueError(f'安装后文件校验失败：{relative}')
            manifest = stage/'manifest.json'
            manifest.write_text(json.dumps(list(originals.values()), indent=2), encoding='utf-8')
            os.replace(manifest, backup/'manifest.json')
        except BaseException:
            try:
                restore_files(game, rollback, reversed(touched))
            except (OSError, ValueError) as exc:
                keep_stage = True
                (stage/'rollback.json').write_text(json.dumps(touched, indent=2), encoding='utf-8')
                raise ValueError(f'自动回退未完成，升级前文件保存在 {rollback}：{exc}') from exc
            if previous:
                for snapshot in copied:
                    snapshot.unlink()
            else:
                shutil.rmtree(backup)
            raise
    finally:
        if not keep_stage:
            shutil.rmtree(stage)
    print(f'已安装 {len(records)} 个文件。备份：{backup}')
    print('请完全退出后重新启动游戏。若快捷方式指定了语言，请使用 -language=chn。')


def main(args=None, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('game', type=Path, help='游戏根目录')
    parser.add_argument('--restore', action='store_true', help='还原安装前的文件')
    args = parser.parse_args(args)
    game = args.game.resolve()
    if game.name.casefold() == 'udkgame':
        game = game.parent
    try:
        game_version(game)
        lock = local_path(game, LOCK)
        try:
            lock.mkdir()
        except FileExistsError as exc:
            raise ValueError(f'此目录已有安装或还原操作：{lock}') from exc
        try:
            if args.restore:
                restore(game)
            else:
                install(game, root)
        finally:
            lock.rmdir()
    except (OSError, ValueError) as exc:
        print(f'操作未完成：{exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
