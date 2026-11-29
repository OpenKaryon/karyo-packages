# SPDX-License-Identifier: GPL-3.0-or-later
"""Observe expiry; never renew signatures or access private keys in CI."""
from datetime import datetime, timedelta, timezone
from email.parser import BytesParser
from email.utils import parsedate_to_datetime
from pathlib import Path
import subprocess
import tempfile
from urllib.request import urlopen

url = 'https://openkaryon.github.io/karyo-packages/apt/dists/trixie/InRelease'
with urlopen(url, timeout=30) as response:
    data = response.read(1_000_001)
if len(data) > 1_000_000:
    raise ValueError('Unexpected Release size')
with tempfile.TemporaryDirectory() as temporary:
    root = Path(temporary)
    (root / 'InRelease').write_bytes(data)
    subprocess.run(['gpgv', '--homedir', temporary, '--keyring',
                    str(Path('keys/karyo-archive-keyring.gpg').resolve()),
                    '--output', str(root / 'Release'), str(root / 'InRelease')], check=True)
    expiry = parsedate_to_datetime(BytesParser().parsebytes((root / 'Release').read_bytes())['Valid-Until'])
if expiry - datetime.now(timezone.utc) <= timedelta(days=7):
    raise SystemExit('Archive expires within seven days: refresh locally and redeploy. Expiry: ' + expiry.isoformat())
print('Signed archive remains valid until ' + expiry.isoformat())
