"""Share installed manifest skills without running installers or replacing user files."""
import argparse
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent


def sources(root, cache, groups, local_only=False):
    for line in (root / 'manifest.txt').read_text(encoding='utf-8').splitlines():
        fields = line.split('#', 1)[0].split()
        if not fields or fields[0] != 'skills':
            continue
        if len(fields) < 5 or any('=' not in opt for opt in fields[5:]):
            raise ValueError('Malformed skill row: ' + line)
        _, name, platform, group, repo, *options = fields
        if group not in groups or (local_only and repo != 'local'):
            continue
        if platform in ('mac', 'mac-arm'):
            import platform as system
            if sys.platform != 'darwin' or (platform == 'mac-arm' and system.machine() != 'arm64'):
                continue
        elif platform != 'all':
            raise ValueError('Unknown platform: ' + platform)
        if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', name):
            raise ValueError('Review unsupported skill row: ' + name)
        parts = dict(opt.split('=', 1) for opt in options)
        if repo == 'local':
            base = root
        else:
            match = re.fullmatch(r'https://github.com/([\w.-]+)/([\w.-]+)', repo)
            if not match:
                raise ValueError('Review unsupported source: ' + repo)
            base = cache / ('__'.join(match.groups()).removesuffix('.git'))
        path = (base / parts.get('path', '.')).resolve()
        if not path.is_relative_to(base.resolve()):
            raise ValueError('Path escapes source: ' + name)
        yield name, path


def share(root, cache, dest, groups, apply=False, local_only=False):
    if dest.is_symlink() or (dest.exists() and not dest.is_dir()):
        raise ValueError('Choose a real destination directory')
    rows = list(sources(root, cache, groups, local_only))
    if len({name for name, _ in rows}) != len(rows):
        raise ValueError('Duplicate skill name')
    for name, source in rows:
        target = dest / name
        doc = source / 'SKILL.md'
        if not doc.is_file() or not doc.resolve().is_relative_to(source):
            yield 'missing', name
        elif target.is_symlink() or target.exists():
            yield ('ok' if target.resolve() == source else 'conflict'), name
        elif not apply:
            yield 'planned', name
        else:
            dest.mkdir(parents=True, exist_ok=True)
            target.symlink_to(source, target_is_directory=True)
            yield 'linked', name


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true', help='create missing links')
    parser.add_argument('--local-only', action='store_true', help='use only skills included in this checkout')
    parser.add_argument('--study', action='store_true', help='include study skills')
    parser.add_argument('--cache', type=Path, default=Path.home()/'.claude/toolkit')
    parser.add_argument('--dest', type=Path, default=Path.home()/'.agents/skills')
    args = parser.parse_args()
    groups = {'core', 'study'} if args.study else {'core'}
    issue = False
    try:
        for state, name in share(ROOT, args.cache.expanduser(), args.dest.expanduser(), groups, args.apply, args.local_only):
            print(state, name)
            issue |= state in ('missing', 'conflict')
    except (OSError, RuntimeError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 2
    return int(issue)


if __name__ == '__main__':
    sys.exit(main())
