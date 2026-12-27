# Karyo package archive

This repository hosts the public identity and deployment workflow for the
Karyo Linux development APT archive. Signed packages are delivered through a
verified Pages artifact; generated binary pools and private signing material
are never committed here. This is a development channel, not a declaration
that the distribution has completed hardware or stability acceptance.

The archive targets Debian 13 (`trixie`), with amd64 and selected i386 runtime
packages. Transport verification on Ubuntu does not make Debian packages an
Ubuntu system upgrade source. Large optional IDE packages remain separate.

The live channel is [available over HTTPS](https://openkaryon.github.io/karyo-packages/).
The current publication selects 84 package candidates. Files reuses the name
header image across tabs and windows. Camera follows the desktop text palette
when showing status messages. Archive and its optional RAR integration move
with Files to maintain their exact version dependencies. All four packages
use version `0.1.0-4+20261227.2`. The other 80 candidates are unchanged.

The [source archive](https://github.com/OpenKaryon/karyo-packages/releases/download/apt-20261227.2/karyo-linux-apt-sources-20261227.2.tar.gz)
maps all 89 binary artifacts to their build inputs. It includes the four
release recipes, the version adjustment applied to the exported Builder
recipes and the updated DE source. Earlier qualifications apply to their
original builds. See `BUILD_FROM_SOURCE.md` for details.

## Public identity

UID: **Karyo Linux Archive Signing**, without email.

- Primary: `D6F59D6D0E6D4AF757A71C2A1C0478E11F9EFA98`, expires 2028-11-28 UTC.
- Signing subkey: `23F172BF23E47170BA549FD9F23745B3D99AF005`, expires 2027-11-29 UTC.

The reviewed public certificate is in `keys/`. Compare the full primary
fingerprint with the independently communicated release identity before
establishing trust. A key fetched from the new archive alone is insufficient.
The keyring package installs only public material and an opt-in source example;
it does not enable the channel or restart services.

The deployed site's instructions provide the exact keyring package path and
hash. After verifying the certificate and initial package, install it with
native APT, then explicitly copy its source example:

```sh
sudo apt install ./karyo-archive-keyring_2026.11.29-3_amd64.deb
sudo install -m 0644 /usr/share/doc/karyo-archive-keyring/examples/karyo.sources \
  /etc/apt/sources.list.d/karyo.sources
sudo apt update
```

Minimal images may configure dpkg to exclude `/usr/share/doc`. In that case,
extract the example from the same already verified package and activate it:

```sh
example_dir=$(mktemp -d)
dpkg-deb --extract ./karyo-archive-keyring_2026.11.29-3_amd64.deb "$example_dir"
sudo install -m 0644 "$example_dir/usr/share/doc/karyo-archive-keyring/examples/karyo.sources" \
  /etc/apt/sources.list.d/karyo.sources
sudo apt update
```

Existing keys and sources remain separate. Neither `apt-key`, global trust,
signature bypass nor nested package installation is used.

## Publication and renewal

The administrator builds indexes locally and signs them with the separate,
passphrase-protected signing subkey. CI has no private key or signing password.
`channel.json` selects an exact release artifact SHA256 and signed publication
descriptor; the workflow checks file hashes, both Release signatures, the
publication signature, public identity, expiry and the 950 MB site budget.

Each publication uses a new `apt-YYYYMMDD.N` release. Upload the complete reviewed
`site.tar` and corresponding source assets before dispatching **Deploy archive**.
The APT source companion maps the exact archive packages and preserves own
snapshots, downstream source closures, required Debian sources and upstream
notices. The complete companion includes the public keyring data package source.
Original vendor source-view and reproduction limits remain documented. The
signed source index describes the exact files and hashes; unrelated ISO base
sources are not an input of this package publication.
Never modify a binary at an already published package/version path. Subsequent
publications retain preceding clean packages and by-hash indexes for cached
clients. Refresh cached indexes with `apt update`. Check the proposed package
changes before upgrading. Existing display manager settings can override the
distribution defaults. Legacy optional integration configuration requires
explicit administrator migration before profile-runtime upgrades.

Release metadata expires after 30 days. Refresh locally and redeploy no later
than day 21 even when package versions do not change. **Check archive expiry**
runs daily and fails when fewer than seven days remain; it cannot renew a
signature. Keep expiry checking enabled on consumers.

## Licensing

The deployment code is GPL-3.0-or-later; see `LICENSE`. Each distributed package
and source component retains its own upstream license. Publication artifacts
contain neither user provisioning nor private credentials.
