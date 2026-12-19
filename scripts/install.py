#!/usr/bin/env python3
"""Preview-first installer for reusable project presets.

Usage:
    python3 scripts/install.py --preset dotnet-maui --target /path/to/app
    python3 scripts/install.py --preset dotnet-maui --target /path/to/app --apply

No network calls. Existing instructions in dual/wbss can only be extended
using --apply --merge-instructions. Legacy presets retain --overwrite.
"""
from __future__ import annotations
import argparse
import hashlib
import stat
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'setups' / 'dotnet'
MAUI = ROOT / 'overlays' / 'maui-cross-platform'
ANGULAR = ROOT / 'setups' / 'angular'
IONIC = ROOT / 'overlays' / 'ionic-angular-capacitor'
AWS_AGENTIC = ROOT / 'setups' / 'aws-agentic-ai'
EFFICIENCY = ROOT / 'overlays' / 'claude-efficiency'
EXCLUDE = {'README.md', 'MAUI_CLAUDE_APPEND.md'}

def digest(file: Path) -> str:
    return hashlib.sha256(file.read_bytes()).hexdigest()

def collect(base: Path, ignore: set[str]) -> dict[Path, Path]:
    files = {}
    for file in sorted(base.rglob('*')):
        if file.is_symlink():
            raise RuntimeError(f'Symlink not permitted in setup: {file}')
        if not file.is_file():
            continue
        relative = file.relative_to(base)
        if (relative.as_posix() in ignore or file.name == '.DS_Store'
                or '__pycache__' in relative.parts or file.suffix in {'.pyc', '.pyo'}):
            continue
        files[relative] = file
    return files

def safe_destination(root: Path, rel: Path) -> Path:
    dest = root
    for part in rel.parts:
        dest = dest / part
        try:
            reparse = bool(getattr(dest.lstat(), 'st_file_attributes', 0) &
                           getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0))
        except FileNotFoundError:
            reparse = False
        if dest.is_symlink() or reparse:
            raise RuntimeError(f'Unsafe link or junction in target: {rel}')
        if dest != root / rel and dest.exists() and not dest.is_dir():
            raise RuntimeError(f'Target parent is not a directory: {rel}')
    if not dest.resolve().is_relative_to(root):
        raise RuntimeError(f'Target escapes repository: {rel}')
    return dest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument('--preset', choices=('dotnet', 'dotnet-maui', 'angular', 'dotnet-angular', 'ionic-angular', 'dotnet-ionic-angular', 'aws-agentic-ai', 'dual', 'wbss'))
    choice.add_argument('--efficiency-only', action='store_true', help='Add common efficiency files to an existing project without a stack preset')
    parser.add_argument('--no-efficiency', action='store_true', help='Opt out of the default efficiency overlay')
    parser.add_argument('--target', type=Path, required=True)
    parser.add_argument('--overlay', action='append', choices=('efficiency',), default=[], help='Optional composable overlay (e.g. --overlay efficiency)')
    parser.add_argument('--apply', action='store_true', help='Actually copy files (default: preview)')
    parser.add_argument('--overwrite', action='store_true', help='Replace conflicting files; BACK UP FIRST')
    parser.add_argument('--merge-instructions', action='store_true',
                        help='Allow dual/wbss to append shared guidance and the Claude import')
    args = parser.parse_args()
    if args.no_efficiency and (args.efficiency_only or args.overlay):
        parser.error('--no-efficiency conflicts with --efficiency-only or --overlay efficiency')
    if args.efficiency_only and args.overwrite:
        parser.error('--efficiency-only preserves all existing files')
    if args.merge_instructions and args.preset not in ('dual', 'wbss'):
        parser.error('--merge-instructions requires dual or wbss')
    if not args.no_efficiency and 'efficiency' not in args.overlay:
        args.overlay.append('efficiency')
    if args.overwrite and not args.apply:
        parser.error('--overwrite requires --apply')
    target = args.target.expanduser().resolve()
    if target == ROOT or ROOT in target.parents or target in ROOT.parents:
        parser.error('Target must be a separate application repository, not this setup repository')
    if not target.is_dir() and args.apply:
        parser.error('Target directory must already exist (create your app repository first)')
    if target.exists() and not target.is_dir():
        parser.error('Target must be a directory')
    if args.preset in ('dual', 'wbss'):
        from dual import install
        extra = {rel.as_posix(): source.read_bytes()
                 for rel, source in collect(EFFICIENCY, {'README.md'}).items()} if 'efficiency' in args.overlay else {}
        return install(ROOT, target, args, extra)
    merged = ({} if args.efficiency_only else collect(AWS_AGENTIC, {'README.md'}) if args.preset == 'aws-agentic-ai'
              else collect(ANGULAR, {'README.md', 'ANGULAR_CLAUDE_APPEND.md'}) if args.preset in ('angular', 'ionic-angular')
              else collect(BASE, {'README.md', 'HANDBOOK.md'}))
    if args.preset in ('dotnet-angular','dotnet-ionic-angular'):
        angular = collect(ANGULAR, {'README.md', 'ANGULAR_CLAUDE_APPEND.md', 'CLAUDE.md'})
        sources_path = Path('knowledge/SOURCES.md')
        if sources_path in angular and sources_path in merged:
            angular[Path('knowledge/ANGULAR_SOURCES.md')] = angular.pop(sources_path)
        merged.update(angular)
    if args.preset == 'dotnet-maui':
        overlay = collect(MAUI, EXCLUDE)
        merged.update(overlay)  # explicit overlay wins only within preset payload
    if args.preset in ('ionic-angular', 'dotnet-ionic-angular'):
        merged.update(collect(IONIC, {'README.md', 'IONIC_CLAUDE_APPEND.md'}))
    if 'efficiency' in args.overlay:
        merged.update(collect(EFFICIENCY, {'README.md'}))
    actions: dict[str, list[Path]] = {'new': [], 'same': [], 'conflict': []}
    for rel, source in sorted(merged.items()):
        destination = safe_destination(target, rel)
        if destination.exists() or destination.is_symlink():
            if not destination.is_file() or destination.is_symlink():
                actions['conflict'].append(rel)
            elif digest(source) == digest(destination):
                actions['same'].append(rel)
            else:
                actions['conflict'].append(rel)
        else:
            actions['new'].append(rel)
    mode = 'APPLY' if args.apply else 'PREVIEW'
    if args.overlay:
        print('Overlays: ' + ', '.join(sorted(set(args.overlay))))
    print(f"{mode}: preset={args.preset or 'efficiency-only'}, target={target}")
    for key, title in [('new','NEW'), ('same','UNCHANGED'), ('conflict','CONFLICT')]:
        print(f'{title} ({len(actions[key])}):')
        for rel in actions[key]:
            print(f'  {rel.as_posix()}')
    if args.apply:
        copied = 0
        for rel in [*actions['new'], *(actions['conflict'] if args.overwrite else [])]:
            source = merged[rel]
            dest = safe_destination(target, rel)
            if dest.exists() and (not args.overwrite or not dest.is_file()):
                print(f'SKIP existing destination: {rel}', file=sys.stderr)
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, dest)
            copied += 1
        print(f'COPIED {copied}. Conflicts skipped: {0 if args.overwrite else len(actions["conflict"])}.')
    else:
        print('DRY RUN ONLY. Re-run with --apply after reviewing the file plan.')
    if 'efficiency' in args.overlay:
        print('NOTE: efficiency files installed by default; the quality hook is optional and disabled until explicitly configured. See overlays/claude-efficiency/README.md.')
    if args.preset == 'aws-agentic-ai':
        print('NOTE: this is a standalone AWS-oriented setup; do not overwrite existing project/Claude instructions without review.')
    if args.preset == 'dotnet-maui':
        print('NOTE: review overlays/maui-cross-platform/MAUI_CLAUDE_APPEND.md and merge guidance into your project CLAUDE.md.')
    if args.preset in ('dotnet-angular','dotnet-ionic-angular'):
        print('NOTE: review setups/angular/ANGULAR_CLAUDE_APPEND.md and merge guidance into your project CLAUDE.md.')
    if args.preset in ('ionic-angular','dotnet-ionic-angular'):
        print('NOTE: merge overlays/ionic-angular-capacitor/IONIC_CLAUDE_APPEND.md into project CLAUDE.md manually.')
    return 0

if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, ValueError) as error:
        print(f'ERROR: {error}', file=sys.stderr)
        raise SystemExit(1)
