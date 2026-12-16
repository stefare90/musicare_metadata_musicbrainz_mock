# Mock Metadata — a test bench for the metadata subsystem

A small **metadata plugin written for testing**, not a provider. It serves fixed, offline
pages and implements **no account at all**, which is the branch the real plugin cannot
cover: `org.musicare.metadata.musicbrainz` always ships `IAuth`/`IUser`/`IListen`, so with it
the app's *no login* path — `auth.status` → `unsupported`, no Account section,
`user.me` and `listen.record` → `unsupported` (history sink off) — is unreachable on a
device.

It is also the only deterministic metadata source: no network, no remote images, the same
pages on every call.

| | |
| :--- | :--- |
| id | `org.musicare.metadata.mock` |
| packageId | `musicare_metadata_musicbrainz_mock` |
| type | `metadata` |
| name | `Mock Metadata` |
| version | `0.3.0` |
| pluginSdkVersion | `8.0.0` (`musicare_metadata_plugin_sdk.CONTRACT_VERSION`) |
| runtime dependencies | none (Pure-Python) |
| artifact | `plugin.zip` in the `v0.3.0` release |

Not meant for end users, and not an example for plugin authors: the point is to be small and
predictable, not reusable.

## What it makes observable

| Behaviour | How the mock produces it |
| :--- | :--- |
| no Account section | no `IAuth` → `auth.status` is `unsupported`, the host hides the section |
| history sink off | no `IListen` → `listen.record` is `unsupported` |
| no user library | no `IUser` → `user.me`, saved tracks/albums/artists are `unsupported` |
| no playlists | no `IPlaylist` → `playlist.*` is `unsupported` |
| Home with two sections | `browse.sections` → *Mock Artists*, *Mock Albums* (`item_type` derived: artist / album) |
| search over fixed content | `search.chips` (tracks, albums, artists, no playlists), `all`, per-category pages |
| album page | album seeded from the track + `album.tracks` (two tracks) |
| artist page | `artist.get_artist`, `artist.top_tracks`, `artist.albums`, empty `artist.related` |
| track page | `track.get_track` |
| no remote images | every `images` list is empty: the app keeps its placeholder |
| no radio / no favourites | `track.radio`, `save`/`unsave` are `unsupported`; the app never calls them without auth |

**What it does not cover: authentication.** Login, rejected tokens, `me` as a signed-in
user and real `listen` submissions stay with the real MusicBrainz plugin (E2E of the
metadata epic); this mock deliberately answers `unsupported` on those domains.

## The catalog

One artist, one album, two tracks — enough for two Home sections, search results and the
detail pages, and small enough to be stable forever:

| id | name |
| :--- | :--- |
| `mock-artist` | Mock Artist |
| `mock-album` | Mock Album (`total_tracks: 2`) |
| `mock-track-one` | Mock Track One (2:00) |
| `mock-track-two` | Mock Track Two (3:00) |

Search matches case-insensitively on the name; `external_uri` values point at
`https://mock.invalid/...` (a reserved TLD, so nothing can be fetched even by mistake).
Unknown ids raise `NotFoundError` → `not_found` on the wire.

## Layout

```
plugin.json          manifest read by the app before installing
src/main.py          get_plugin() entry point expected by the runtime
src/plugin.py        fixed catalog, browse/search/album/artist/track
test/test_plugin.py  manifest/contract drift, pages, paging, unsupported domains
```

## Build and test

The SDK and the builder are **development** dependencies (`requirements-dev.txt`, both from
`musicare_plugin_sdk@main`); they never ship in the archive. The runtime needs nothing.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q          # 17 tests
.venv/bin/musicare-build               # plugin.zip (2.3 KB, 4 files)
```

The builder validates the manifest, checks the `get_plugin()` factory, audits the bundle for
native binaries and drops bytecode.

## Install on a device

The app discovers plugins from GitHub: repositories tagged with the `musicare-plugin` topic,
the **latest** release, the **first** asset ending in `.zip`, and `plugin.json` read from
inside that zip. The asset must therefore be named `plugin.zip`, and the version in
`plugin.json` must match the release tag (`v0.3.0`). Installation downloads
`releases/download/v<version>/plugin.zip`.

After *Settings → Plugins → Replace…* with this plugin frozen on device, the Home shows the
two mock sections and the plugin detail page has **no** Account section.

## Publish

```bash
.venv/bin/musicare-build
gh release create v0.3.0 plugin.zip --title "Mock Metadata 0.3.0" --notes-file notes.md
```

Bump `plugin.json` **and** `PLUGIN_VERSION` in `src/plugin.py` together: the manifest decides
what the app installs, the class decides what the runtime reports, and a test compares them.
`pluginSdkVersion` is checked against the installed host (`metadataContractVersion`): a plugin
built for another contract is rejected at install time.

`0.3.0` is the first release with source in this repository: `0.1.0` and `0.2.0` were copies
of the MusicBrainz plugin (contract `7.0.0`, rejected by the app) published as zip-only
artifacts, so their tags and releases stay where they are and the new build continues from
them.

## License

This plugin is licensed under the **GNU General Public License v3.0 only** (`GPL-3.0-only`);
see [`LICENSE`](LICENSE). It is free and open source, and commercial use is allowed. Anyone
who distributes the plugin or modified versions must publish the source code under the same
license.

Releases already published (v0.3.0) remain under the license with which they were released.
