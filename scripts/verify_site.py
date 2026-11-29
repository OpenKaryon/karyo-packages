# SPDX-License-Identifier: GPL-3.0-or-later
"""Verify a locally signed static archive before Pages receives it."""
import argparse
from datetime import datetime, timedelta, timezone
from email.parser import BytesParser
from email.utils import parsedate_to_datetime
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def verify(site, channel, keyring):
    raw = (site / 'publication.json').read_bytes()
    if hashlib.sha256(raw).hexdigest() != channel['publication_sha256']:
        raise ValueError('Publication descriptor differs from the reviewed channel')
    manifest = json.loads(raw)
    primary = channel['primary_fingerprint']
    signer = channel['signing_fingerprint']
    if manifest['trusted_fingerprint'] != primary:
        raise ValueError('Unexpected archive identity')
    with tempfile.TemporaryDirectory() as temporary:
        def signature(path, data=None, output=None):
            command = ['gpgv', '--homedir', temporary, '--keyring', str(keyring.resolve()), '--status-fd=1']
            if output:
                command += ['--output', str(output)]
            command += [str(path)]
            if data:
                command += [str(data)]
            result = subprocess.run(command, capture_output=True, text=True, check=True)
            rows = [line.split() for line in result.stdout.splitlines() if line.startswith('[GNUPG:] VALIDSIG ')]
            if len(rows) != 1 or rows[0][2] != signer or rows[0][-1] != primary:
                raise ValueError('Signature does not match the reviewed signing subkey')
        signature(site / 'publication.sig', site / 'publication.json')
        release = site / 'apt/dists/trixie/Release'
        plain = Path(temporary) / 'Release'
        signature(release.with_name('InRelease'), output=plain)
        signature(release.with_name('Release.gpg'), release)
        # Cleartext extraction can retain one separating LF between the signed
        # text and armor. The detached signature above binds exact Release bytes.
        if plain.read_bytes() not in (release.read_bytes(), release.read_bytes() + bytes([10])):
            raise ValueError('Release signature contents disagree')
    observed = []
    for path in site.rglob('*'):
        if path.is_symlink():
            raise ValueError('Site contains a symbolic link')
        if path.is_dir():
            continue
        if not path.is_file():
            raise ValueError('Site contains a non-regular file')
        name = path.relative_to(site).as_posix()
        if name not in ('publication.json', 'publication.sig'):
            observed.append({'file': name, 'sha256': digest(path), 'bytes': path.stat().st_size})
    observed.sort(key=lambda row: row['file'])
    if observed != manifest['files']:
        raise ValueError('Site files differ from the signed publication descriptor')
    size = sum(row['bytes'] for row in observed)
    if size != manifest['site_bytes'] or size > 950_000_000:
        raise ValueError('Site exceeds the selected Pages budget')
    fields = BytesParser().parsebytes(release.read_bytes())
    created = parsedate_to_datetime(fields['Date'])
    expiry = parsedate_to_datetime(fields['Valid-Until'])
    now = datetime.now(timezone.utc)
    if created > now + timedelta(minutes=5) or expiry - now < timedelta(hours=24):
        raise ValueError('Release metadata is not fresh enough to deploy')
    if fields['Codename'] != 'trixie' or expiry.isoformat() != channel['valid_until']:
        raise ValueError('Unexpected archive distribution or expiry')
    if digest(site / 'apt/archive-keyring.gpg') != digest(keyring):
        raise ValueError('Published public certificate differs from the reviewed certificate')
    return {'status': 'verified', 'files': len(observed), 'site_bytes': size, 'valid_until': expiry.isoformat()}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('site', type=Path)
    parser.add_argument('--channel', type=Path, default=Path('channel.json'))
    parser.add_argument('--keyring', type=Path, default=Path('keys/karyo-archive-keyring.gpg'))
    args = parser.parse_args()
    print(json.dumps(verify(args.site, json.loads(args.channel.read_text()), args.keyring)))
