#!/usr/bin/env python3
"""Dependency-free structural validation (does not validate runtime build or skills effectiveness)."""
from __future__ import annotations
from pathlib import Path
import json
import re
import sys
import subprocess
ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT/'setups'/'dotnet'
MAUI = ROOT/'overlays'/'maui-cross-platform'
ANGULAR = ROOT/'setups'/'angular'
IONIC = ROOT/'overlays'/'ionic-angular-capacitor'
AWS_AGENTIC = ROOT/'setups'/'aws-agentic-ai'
EFFICIENCY = ROOT/'overlays'/'claude-efficiency'
GLOBAL = ROOT/'global'/'claude'
errors=[]
subprocess.run([sys.executable, "-I", "-B", str(BASE/"scripts/validate-setup.py"),
                "--maui-overlay", str(MAUI)], check=True)
for file in ('README.md','LICENSE','CONTRIBUTING.md','SECURITY.md','scripts/install.py','scripts/install-global.py','docs/GLOBAL_CLAUDE_PROFILE.md'):
    if not (ROOT/file).is_file(): errors.append(f'Missing {file}')
for root in (BASE,MAUI,ANGULAR,IONIC,AWS_AGENTIC,EFFICIENCY,ROOT/"setups/dual",ROOT/"setups/wbss"):
    if not root.is_dir(): errors.append(f'Missing {root.relative_to(ROOT)}'); continue
    for p in root.rglob('*'):
        if p.is_symlink(): errors.append(f'Symlink forbidden: {p}')
    claude=root/'.claude'
    for folder in ('agents','rules','skills'):
        for p in (claude/folder).rglob('*.md'):
            if root == BASE and folder == "skills" and p.parent.name == "references":
                continue  # Validated with its owning .NET entry point above.
            body=p.read_text(encoding='utf-8')
            if not re.match(r'^---\n[\s\S]*?\n---\n',body):
                errors.append(f'Invalid frontmatter: {p}')
                continue
            frontmatter=body.split('\n---\n',1)[0]
            if folder!='rules' and ('name:' not in frontmatter or 'description:' not in frontmatter):
                errors.append(f'Missing name/description: {p}')
            if folder=='skills':
                if not body.split('\n---\n', 1)[1].strip(): errors.append(f'Empty skill: {p}')
                if p.name!='SKILL.md': errors.append(f'Skill filename must be SKILL.md: {p}')
                if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',p.parent.name):
                    errors.append(f'Invalid skill directory name: {p.parent}')
    for p in root.rglob('*'):
        if p.is_file() and p.suffix.lower() in ('.p12','.pfx','.mobileprovision','.jks','.keystore','.pem','.key','.env'):
            errors.append(f'Possible private credential: {p}')
settings=BASE/'.claude'/'settings.json'
if settings.is_file():
    try:
        j=json.loads(settings.read_text(encoding='utf-8'))
        if not isinstance(j.get('permissions',{}).get('deny'),list):
            errors.append('Expected permissions.deny array')
    except Exception as e: errors.append(f'Bad settings.json: {e}')
else: errors.append('Missing settings.json')
for rel in ('rules/ai-engineering-efficiency.md', 'skills/context-maintenance/SKILL.md'):
    if not (GLOBAL/rel).is_file(): errors.append(f'Missing global profile asset: {rel}')
if GLOBAL.is_dir():
    for path in GLOBAL.rglob('*'):
        if path.is_symlink(): errors.append(f'Symlink forbidden: {path}')
        if path.is_file() and path.suffix.lower() != '.md':
            errors.append(f'Unexpected global profile file: {path}')
print('Core skills:',len(list((BASE/'.claude'/'skills').glob('*/SKILL.md'))))
print('AWS agentic skills:',len(list((AWS_AGENTIC/'.claude'/'skills').glob('*/SKILL.md'))))
print('Efficiency skills:',len(list((EFFICIENCY/'.claude'/'skills').glob('*/SKILL.md'))))
if not (EFFICIENCY/'.claude'/'hooks'/'quality_guard.py').is_file(): errors.append('Missing efficiency quality guard')
if not (EFFICIENCY/'scripts'/'activate_quality_hook.py').is_file(): errors.append('Missing efficiency hook activator')
if len(list((AWS_AGENTIC/'.claude'/'skills').glob('*/SKILL.md'))) < 3: errors.append('AWS agentic setup requires at least three skills')
print('MAUI skills:',len(list((MAUI/'.claude'/'skills').glob('*/SKILL.md'))))
print('MAUI agents:',len(list((MAUI/'.claude'/'agents').glob('*.md'))))
print('Angular skills:',len(list((ANGULAR/'.claude'/'skills').glob('*/SKILL.md'))))
print('Angular agents:',len(list((ANGULAR/'.claude'/'agents').glob('*.md'))))
print('Ionic skills:',len(list((IONIC/'.claude'/'skills').glob('*/SKILL.md'))))
print('Ionic agents:',len(list((IONIC/'.claude'/'agents').glob('*.md'))))
if len(list((IONIC/'.claude'/'skills').glob('*/SKILL.md'))) < 10: errors.append('Missing Ionic skills')
for err in errors: print('ERROR:',err)
if errors: sys.exit(1)
subprocess.run([sys.executable, '-B', '-m', 'unittest', 'discover', '-s', str(ROOT/'tests')], check=True)
print('PASS: file layout, basic metadata and sample-secret file extension checks.')
print('NOTE: no actual .NET, Xcode, Android, UI, store or model invocation was run.')
