#!/usr/bin/env python3
"""Fetch the pinned public sources into WORK and add our patches. Downloads no KDK, Xcode or iOS files."""
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys

REPO = Path(__file__).resolve().parents[1]
WORK = Path(sys.argv[1]).resolve()
BUILDER = ('https://github.com/blacktop/darwin-xnu-build.git', '663906528d1cd5ea8fde7de6f16de73db9511549')
XNU = ('https://github.com/apple-oss-distributions/xnu.git', '1b191cb58250d0705d8a51287127505aa4bc0789')  # xnu-8796.141.3
WRITE_BLOCK = ('0196-sagit-ufs-write-block.patch', 'c1ad9145f03dcb505ae456d7c5c1d07d372576467748f4df593f0cc2e51105b9')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fetch(source, target):
    url, commit = source
    target.mkdir(parents=True)
    for command in (['init', '-q'], ['fetch', '-q', '--depth', '1', url, commit], ['checkout', '-q', '--detach', 'FETCH_HEAD']):
        subprocess.run(['git', '-C', str(target), *command], check=True)
    head = subprocess.run(['git', '-C', str(target), 'rev-parse', 'HEAD'], check=True, capture_output=True, text=True).stdout.strip()
    assert head == commit, f'{url} is at {head}, not {commit}'


def replace(text, old, new):
    assert text.count(old) == 1, f'build.sh changed, {text.count(old)} matches for: {old[:70]}'
    return text.replace(old, new)


def cut(text, start, end, new):
    """Replace everything from start up to and including end."""
    assert text.count(start) == 1, f'build.sh changed, {text.count(start)} matches for: {start[:70]}'
    a = text.index(start)
    b = text.index(end, a) + len(end)
    return text[:a] + new + text[b:]


assert not WORK.exists(), f'{WORK} already exists'
listed = dict(reversed(line.split(maxsplit=1)) for line in (REPO / 'patches.sha256').read_text().splitlines())
assert listed == {p.name: sha(p) for p in (REPO / 'patches').iterdir()}, 'the patch series was changed'
assert listed[WRITE_BLOCK[0]] == WRITE_BLOCK[1], 'patch 0196 (the UFS write block) was changed'

fetch(BUILDER, WORK)
fetch(XNU, WORK / 'xnu')
for source in [*(REPO / 'patches').iterdir(), *(REPO / 'compat-xcode16').iterdir()]:
    assert not (WORK / 'patches' / source.name).exists(), source.name
    shutil.copy2(source, WORK / 'patches' / source.name)

path = WORK / 'build.sh'
s = path.read_text()
# Same change as in our Xcode 15 builds: the phone's CPU needs plain arm64.
s = replace(s, 'ARCHS="x86_64 arm64e" VALID_ARCHS="x86_64 arm64e"',
            'ARCHS="arm64" VALID_ARCHS="arm64" OTHER_CFLAGS=\'$(inherited) -mcpu=kryo\'')
s = replace(s, '        build_xnu\n',
            '        python3 "$SAGIT_REPO/scripts/audit.py" before "$WORK_DIR/xnu" "$SAGIT_OUT"\n        build_xnu\n')
# The downloads of a KDK, of Xcode and of ipsw are cut out. Reaching one of them stops the build.
stop = 'error "FORBIDDEN DOWNLOAD: %s"\n%sexit 1\n'
s = cut(s, '        KDK_URL=$(curl', "hdiutil detach '/Volumes/Kernel Debug Kit'\n        ls -lah /Library/Developer/KDKs\n",
        '        ' + stop % ('Kernel Debug Kit', ' ' * 8))
s = cut(s, '        running "Installing XCode"\n', 'xcodebuild -runFirstLaunch\n', '        ' + stop % ('Xcode', ' ' * 8))
s = cut(s, '        running "Installing ipsw..."\n', 'brew install blacktop/tap/ipsw\n', '        ' + stop % ('ipsw', ' ' * 8))
for word in ('KdkSupportPkg', 'KDK_URL', 'KDK.dmg', 'KernelDebugKit.pkg', 'ipsw download', 'xcodes install'):
    assert word not in s, f'build.sh still contains {word}'
path.write_text(s)
print(f'prepared {WORK}: {len(listed)} unchanged patches and {len(list((REPO / "compat-xcode16").iterdir()))} Xcode 16 compatibility patch')
