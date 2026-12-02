#!/usr/bin/env python3
"""audit.py before|after XNU OUT: check that exactly the intended source is compiled."""
import hashlib
import json
from pathlib import Path
import re
import sys

REPO = Path(__file__).resolve().parents[1]
when, source, out = sys.argv[1], Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve()
# Generic patches of the builder that don't fit this XNU version. The Xcode 15 builds skip the same four.
NORMAL_SKIPS = {'TrustCache.patch', 'iobuffermemd_monterey.patch', 'skywalk_sonoma.patch', 'syntax_checker_sonoma.patch'}

manifest = {}
for p in sorted(source.rglob('*')):
    relative = p.relative_to(source)
    if p.is_file() and '.git' not in relative.parts and '__pycache__' not in relative.parts:
        manifest[str(relative)] = hashlib.sha256(p.read_bytes()).hexdigest()
for line in (REPO / 'expected-source.sha256').read_text().splitlines():
    digest, name = line.split(maxsplit=1)
    assert manifest.get(name) == digest, f'source file differs: {name}'
path = out / 'source-tree.json'
if when == 'before':
    path.write_text(json.dumps(manifest, sort_keys=True, indent=2) + '\n')
else:
    assert manifest == json.loads(path.read_text()), 'source changed during compilation'
    log = (out / 'kernel-build.log').read_text(errors='replace')
    skipped = {Path(x).name for x in re.findall(r'Skipping patch (\S+)', log)}
    assert skipped == NORMAL_SKIPS, f'unexpected set of skipped patches: {sorted(skipped ^ NORMAL_SKIPS)}'
    applied = {Path(x).name for x in re.findall(r'Applying patch: (\S+)', log)}
    ours = {p.name for d in ('patches', 'compat-xcode16') for p in (REPO / d).glob('*.patch')}
    assert ours <= applied, f'patches not applied: {sorted(ours - applied)}'
print(f'SOURCE AUDIT PASS ({when}), {len(manifest)} files', flush=True)
