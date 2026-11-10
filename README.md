# MusicBrainz (mock) — MusicAre metadata plugin

A **mock build** of the official MusicAre metadata plugin, published separately so the
MusicAre app can install **two plugins of type `metadata`** and exercise **plugin
switching**. It is not a fork: the behaviour is the official provider's, only the identity
differs. It is not meant for end users.

| | |
| :--- | :--- |
| id | `org.musicare.metadata.musicbrainz.mock` |
| version | `0.2.0` |
| pluginSdkVersion | `7.0.0` |
| type | `metadata` |

The artifact is **`plugin.zip` in the [v0.2.0 release](../../releases/tag/v0.2.0)**
(178,283 bytes, 40 files,
`sha256 05a2e1a8326f35e120d9732cf79346884fff9f89661fc531030b7e7ea570244f`).

## What changed in 0.2.0

`0.1.0` declared `pluginSdkVersion 6.0.0`, so an app built on the metadata host SDK
**7.0.0** refuses it at the version gate and the *replace plugin* flow cannot be exercised
on a device. `0.2.0` is rebuilt from upstream **4.0.0** (contract `7.0.0`) and differs from
it only in identity.

The mock **implements `listen`**, because it is a copy of the real plugin. That means it
**cannot** be used to exercise the `unsupported` branch of the app's history sink: that
branch stays covered by the app's unit tests.

## Why this repository has no source

The app never reads the repository. Plugin discovery takes each repository's **latest
release**, downloads the **first asset whose name ends in `.zip`** and reads **only
`plugin.json` from inside it**. A single `plugin.zip` asset per release is the whole
contract, so this repository only documents the mock; the code lives upstream.

## Identity diff

The entire difference from the official plugin, pinned at tag
[`v4.0.0`](https://github.com/stefare90/musicare_metadata_musicbrainz_plugin/tree/v4.0.0)
(commit `cf4b3a1`). Save it as `identity.patch`: it applies cleanly with `git apply`.

Upstream `v4.0.1` exists and only changes the message of a rejected `submit-listens`; a
switching fixture does not need it, so the mock stays on the `4.0.0` tree.

```diff
--- a/plugin.json
+++ b/plugin.json
@@ -1,11 +1,11 @@
 {
-    "id": "org.musicare.metadata.musicbrainz",
-    "packageId": "musicare_metadata_musicbrainz_plugin",
+    "id": "org.musicare.metadata.musicbrainz.mock",
+    "packageId": "musicare_metadata_musicbrainz_mock",
     "type": "metadata",
-    "name": "MusicBrainz & ListenBrainz",
-    "version": "4.0.0",
+    "name": "MusicBrainz (mock)",
+    "version": "0.2.0",
     "pluginSdkVersion": "7.0.0",
     "author": "MusicAre Team",
-    "description": "Metadata, recommendations and user library provided by MusicBrainz, ListenBrainz, Wikidata and Wikimedia.",
-    "repository": "https://github.com/stefare90/musicare_metadata_musicbrainz_plugin"
+    "description": "Mock metadata provider used to test plugin switching in the MusicAre app.",
+    "repository": "https://github.com/stefare90/musicare_metadata_musicbrainz_mock"
 }
--- a/src/plugin.py
+++ b/src/plugin.py
@@ -32,9 +32,9 @@
 from .segments.track import MusicBrainzTrack
 from .segments.user import MusicBrainzUser
 
-PLUGIN_ID = "org.musicare.metadata.musicbrainz"
-PLUGIN_NAME = "MusicBrainz & ListenBrainz"
-PLUGIN_VERSION = "4.0.0"
+PLUGIN_ID = "org.musicare.metadata.musicbrainz.mock"
+PLUGIN_NAME = "MusicBrainz (mock)"
+PLUGIN_VERSION = "0.2.0"
 USER_AGENT = user_agent_for(PLUGIN_VERSION)
 
 
--- a/test/test_plugin_loader.py
+++ b/test/test_plugin_loader.py
@@ -15,8 +15,8 @@
     plugin = get_plugin()
 
     assert isinstance(plugin, BaseMetadataPlugin)
-    assert plugin.id == "org.musicare.metadata.musicbrainz"
-    assert plugin.name == "MusicBrainz & ListenBrainz"
+    assert plugin.id == "org.musicare.metadata.musicbrainz.mock"
+    assert plugin.name == "MusicBrainz (mock)"
     # The runtime reports ``plugin.version``, and the build validates ``plugin.json``:
     # they are two separate sources that must never drift (a release bumped only the
     # manifest and the runtime kept reporting the old version).
```

## Rebuild

```bash
# 1. the upstream tree, pinned, with no .git
git clone --depth 1 --branch v4.0.0 \
  https://github.com/stefare90/musicare_metadata_musicbrainz_plugin.git /tmp/mock
rm -rf /tmp/mock/.git
cd /tmp/mock
git apply /path/to/identity.patch    # the diff above

# 2. suite and package
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest test/ -q   # 222 passed, 13 deselected (live) — v0.2.0 build
.venv/bin/musicare-build              # plugin.zip: 178,283 bytes, 40 files

# 3. the manifest inside the zip is what the app reads: check it
unzip -p plugin.zip plugin.json

# 4. publish
gh release upload v0.2.0 plugin.zip --clobber
```

`plugin.version` is reported by `src/plugin.py` while `plugin.json` is validated by the
builder: both must carry the same version (the upstream `test_plugin_loader.py` enforces
it), so bump them together.

## Verification of this build

- `pytest test/ -q` → **222 passed**, 13 deselected (equivalent tree, identity-only diff)
- platform harness on Linux (`weekly`, 6 required methods) → **PASS**, runtime reports
  `MusicBrainz (mock)` / `org.musicare.metadata.musicbrainz.mock` / `v0.2.0`
- manifest read from **inside** `plugin.zip`: id `…musicbrainz.mock`, `pluginSdkVersion
  7.0.0`

## Notes

- **Why a separate id.** The app identifies an install by `manifest.id`, and the metadata
  runtime keys its per-plugin data directory — `auth.json` included — by `plugin.id`
  (`metadata_engine.py`). Keeping the official id would make the mock share the real
  plugin's login and report the wrong identity at runtime.
- **Behaviour is frozen on purpose.** A test fixture should not change under the tests;
  rebuild only when the real plugin's behaviour has to be re-verified, and bump the
  version if the identity patch changes.
- **Contract pairing.** The mock's `pluginSdkVersion` must match the host SDK of the app
  under test (`7.0.0` for app `1.0.5` and newer). The audio mock is a separate artifact
  with its own contract, still `1.0.0`.
