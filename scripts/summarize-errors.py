#!/usr/bin/env python3
"""summarize-errors.py LOG: list each different build error once, grouped by message. Changes nothing."""
from collections import defaultdict
from pathlib import Path
import re
import sys

log = re.sub(r'\x1b\[[0-9;]*m', '', Path(sys.argv[1]).read_text(errors='replace'))
groups = defaultdict(set)
for line in log.splitlines():
    if m := re.match(r'\s*(\S+?):(\d+):\d+: (?:fatal )?error: (.*)', line):
        where = re.sub(r'^.*/(xnu|build|fakeroot|libdispatch|dtrace|bootstrap_cmds|Libsystem)/', r'\1/', m[1]) + ':' + m[2]
        groups[m[3]].add(where)
    elif m := re.match(r'\s*((?:clang|clang\+\+|ld|iig|xcodebuild|mig)(?:\[\d+\])?: (?:fatal )?error:? .*|ld: (?!warning).*|Undefined symbols.*|\[error\].*)', line):
        groups[m[1][:300]].add('-')
    elif re.match(r'.*\*\* (?:BUILD|INSTALL|INSTALLHDRS) FAILED \*\*', line):
        groups[line.strip()].add('-')
print(f'## XCODE 16 build: {len(groups)} different error messages\n')
for message, places in sorted(groups.items(), key=lambda x: -len(x[1])):
    print(f'- `{message}`')
    for place in sorted(places)[:6]:
        print(f'  - {place}')
    if len(places) > 6:
        print(f'  - and {len(places) - 6} more places')
if not groups:
    print('None found in the log. If the build failed, read the end of kernel-build.log.')
