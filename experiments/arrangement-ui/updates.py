"""Authenticated private CI downloads using the user's GitHub CLI login."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import tempfile
from zipfile import ZipFile

REPO = 'repos/daniielaguiilar-gif/Music-Project'
WORKFLOW = 'native-diagnostic.yml'
ARTIFACT = 'MusicProject-Windows-x64'
BRANCH = 'design%2Fflagship-devices'
CREATE_NO_WINDOW = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


def command(path):
    cli = shutil.which('gh')
    if not cli:
        raise RuntimeError('Install GitHub CLI and sign in to the account with repository access to check private builds.')
    return [cli, 'api', path]


def api(path):
    result = subprocess.run(command(path), capture_output=True, timeout=25, creationflags=CREATE_NO_WINDOW)
    if result.returncode:
        raise RuntimeError('GitHub could not authorize this update check. Sign in to GitHub CLI with the repository account.')
    return json.loads(result.stdout)


def latest(current):
    runs = api(f'{REPO}/actions/workflows/{WORKFLOW}/runs?branch={BRANCH}&status=success&per_page=10')
    for run in runs['workflow_runs']:
        artifacts = api(f'{REPO}/actions/runs/{run["id"]}/artifacts?name={ARTIFACT}')
        for item in artifacts['artifacts']:
            digest = item.get('digest', '')
            if (item['name'] == ARTIFACT and not item['expired']
                    and re.fullmatch(r'sha256:[0-9a-f]{64}', digest)):
                return None if run['head_sha'] == current else (run['head_sha'], item['id'], digest[7:])
    raise RuntimeError('No current verified Windows build is available.')


def extract_update(archive, destination):
    with ZipFile(archive) as package:
        infos = package.infolist()
        if sum(item.file_size for item in infos) > 250 * 1024 * 1024:
            raise ValueError('Update expands beyond the allowed size')
        for item in infos:
            name = PurePosixPath(item.filename)
            if (name.is_absolute() or '..' in name.parts or '\\' in item.filename
                    or ':' in item.filename or (item.external_attr >> 16) & 0o170000 == 0o120000):
                raise ValueError('Update contains an invalid file path')
        package.extractall(destination)


def install(update, root):
    revision, artifact, digest = update
    if not re.fullmatch(r'[0-9a-f]{40}', revision):
        raise ValueError('Invalid update revision')
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as directory:
        staging = Path(directory)
        archive = staging / 'build.zip'
        with archive.open('wb') as stream:
            result = subprocess.run(command(f'{REPO}/actions/artifacts/{int(artifact)}/zip'),
                                    stdout=stream, stderr=subprocess.PIPE, timeout=120,
                                    creationflags=CREATE_NO_WINDOW)
        if result.returncode:
            raise RuntimeError('GitHub could not download the private build.')
        with archive.open('rb') as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != digest:
                raise ValueError('Update checksum did not match GitHub')
        package = staging / 'package'
        extract_update(archive, package)
        exe = package / 'MusicProject.exe'
        if not exe.is_file() or not (package / '_internal' / 'session_bridge.dll').is_file():
            raise ValueError('Update is missing application files')
        if (package / 'BUILD-REVISION.txt').read_text(encoding='utf-8-sig').strip() != revision:
            raise ValueError('Update revision does not match the selected build')
        target = root / revision
        try:
            package.rename(target)
        except FileExistsError:
            # Keep a previously installed copy intact and use this verified download.
            target = root / (revision + '-' + staging.name)
            package.rename(target)
    return target / 'MusicProject.exe'
