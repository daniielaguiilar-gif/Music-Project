"""Stage a private diagnostic ZIP; never open a device or install a driver."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import zipfile

JUCE_REV = 'dabd5ad13cd869cba41046947fffc8e5ce5cd662'
FILES = ('CMakeLists.txt', 'native_main.cpp', 'probe_core.hpp', 'core_checks.cpp', 'README.md', 'host_scan.py', 'package_probe.py')


def package(root, dependency, build, output, platform, revision):
    if platform not in ('windows', 'macos') or not re.fullmatch(r'[0-9a-f]{40}', revision):
        raise ValueError('invalid platform or project revision')
    actual = subprocess.check_output(['git', '-C', str(dependency), 'rev-parse', 'HEAD'], text=True).strip()
    if actual != JUCE_REV:
        raise ValueError('unexpected JUCE revision')
    name = 'music_device_diagnostic.exe' if platform == 'windows' else 'music_device_diagnostic'
    candidates = [p for p in build.rglob(name) if p.is_file()]
    if len(candidates) != 1:
        raise ValueError(f'expected one diagnostic executable, found {len(candidates)}')
    src = root / 'experiments/device-diagnostic'
    entries = {name: candidates[0], 'START-HERE.md': root / 'docs/MODEL12_TEST_GUIDE.md',
               'JUCE-LICENSE.md': dependency / 'LICENSE.md',
               **{'source/' + f: src / f for f in FILES}}
    payload = {k: p.read_bytes() for k, p in entries.items()}
    manifest = {'project_revision': revision, 'juce_revision': actual, 'platform': platform,
                'asio_enabled': platform == 'windows', 'purpose': 'private internal diagnostic only',
                'source_repository': 'https://github.com/daniielaguiilar-gif/Music-Project',
                'juce_source': 'https://github.com/juce-framework/JUCE/tree/' + actual,
                'files_sha256': {k: hashlib.sha256(v).hexdigest() for k, v in payload.items()}}
    output.parent.mkdir(parents=True, exist_ok=True)
    tmp = output.with_suffix('.tmp')
    try:
        with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as z:
            for k, data in payload.items():
                info = zipfile.ZipInfo(k)
                info.create_system = 3
                info.external_attr = (0o100755 if k == name else 0o100644) << 16
                z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED)
            z.writestr('manifest.json', json.dumps(manifest, indent=2) + '\n')
        with zipfile.ZipFile(tmp) as z:
            if z.testzip() is not None or any(hashlib.sha256(z.read(k)).hexdigest() != h for k, h in manifest['files_sha256'].items()):
                raise ValueError('archive verification failed')
        os.replace(tmp, output)
    finally:
        tmp.unlink(missing_ok=True)
    return manifest


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--juce', type=Path, required=True)
    p.add_argument('--build', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--platform', choices=['windows', 'macos'], required=True)
    p.add_argument('--revision', required=True)
    a = p.parse_args()
    print(json.dumps(package(a.root, a.juce, a.build, a.output, a.platform, a.revision), indent=2))
