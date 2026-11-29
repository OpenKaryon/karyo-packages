# SPDX-License-Identifier: GPL-3.0-or-later
"""Fetch the exact public release artifact selected by the reviewed channel."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import tarfile
import tempfile

channel = json.loads(Path('channel.json').read_text())
tag = channel['release_tag']
if not re.fullmatch(r'apt-[0-9]{8}\.[0-9]+', tag):
    raise ValueError('Unexpected publication tag')
release = json.loads(subprocess.check_output([
    'gh', 'api', 'repos/OpenKaryon/karyo-packages/releases/tags/' + tag], text=True))
assets = {item['name']: item for item in release['assets']}
for expected in channel['source_assets']:
    actual = assets.get(expected['file'])
    if (actual is None or actual['size'] != expected['bytes']
            or actual.get('digest') != 'sha256:' + expected['sha256']):
        raise ValueError('Required corresponding source asset is absent or changed')
with tempfile.TemporaryDirectory() as temporary:
    subprocess.run(['gh', 'release', 'download', tag, '--repo', 'https://github.com/OpenKaryon/karyo-packages',
                    '--pattern', 'site.tar', '--dir', temporary], check=True)
    archive = Path(temporary) / 'site.tar'
    with archive.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != channel['site_tar_sha256']:
            raise ValueError('Release artifact differs from the reviewed SHA256')
    destination = Path('site')
    destination.mkdir()
    with tarfile.open(archive, 'r:') as stream:
        members = stream.getmembers()
        if len(members) > 1000 or sum(member.size for member in members) > 950_000_000:
            raise ValueError('Archive exceeds the selected site budget')
        names = set()
        for member in members:
            name = PurePosixPath(member.name)
            if (not member.isfile() or name.is_absolute() or '..' in name.parts
                    or '\\' in member.name or ':' in member.name or member.name in names):
                raise ValueError('Deployment archive must contain distinct regular relative files only')
            names.add(member.name)
        stream.extractall(destination, filter='data')
subprocess.run(['python3', 'scripts/verify_site.py', 'site'], check=True)
