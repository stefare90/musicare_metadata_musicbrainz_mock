import ast
import json
from pathlib import Path

import pytest

from musicare_metadata_plugin_sdk import (
    CONTRACT_VERSION,
    Album,
    Artist,
    NotFoundError,
    SearchCategory,
    Track,
)

from src.plugin import (
    ALBUM,
    ARTIST,
    PLUGIN_ID,
    PLUGIN_NAME,
    PLUGIN_VERSION,
    TRACKS,
    MockMetadataPlugin,
)

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))


@pytest.fixture
def plugin() -> MockMetadataPlugin:
    return MockMetadataPlugin()


def test_manifest_matches_the_plugin(plugin):
    assert MANIFEST["id"] == plugin.id == PLUGIN_ID
    assert MANIFEST["name"] == plugin.name == PLUGIN_NAME
    assert MANIFEST["version"] == plugin.version == PLUGIN_VERSION
    assert MANIFEST["type"] == "metadata"
    assert MANIFEST["packageId"] == "musicare_metadata_musicbrainz_mock"


def test_manifest_targets_the_installed_metadata_contract():
    assert MANIFEST["pluginSdkVersion"] == CONTRACT_VERSION


def test_browse_has_two_sections(plugin):
    page = plugin.browse.sections()

    assert [section.id for section in page.items] == ["mock-artists", "mock-albums"]
    assert page.total == 2


def test_section_items_are_single_typed_pages(plugin):
    artists = plugin.browse.section_items("mock-artists")
    albums = plugin.browse.section_items("mock-albums")

    assert [item.id for item in artists.items] == [ARTIST.id]
    assert all(isinstance(item, Artist) for item in artists.items)
    assert [item.id for item in albums.items] == [ALBUM.id]
    assert all(isinstance(item, Album) for item in albums.items)


def test_pages_are_paginated(plugin):
    page = plugin.search.tracks("mock", offset=1, limit=1)

    assert [track.id for track in page.items] == ["mock-track-two"]
    assert (page.total, page.offset, page.limit) == (2, 1, 1)
    assert plugin.search.tracks("mock", offset=5, limit=1).items == []


def test_unknown_section_is_not_found(plugin):
    with pytest.raises(NotFoundError):
        plugin.browse.section_items("nope")


def test_chips_list_only_the_implemented_categories(plugin):
    assert plugin.search.chips() == [
        SearchCategory.TRACKS,
        SearchCategory.ALBUMS,
        SearchCategory.ARTISTS,
    ]


def test_search_all_returns_the_fixed_catalog(plugin):
    result = plugin.search.all("mock")

    assert [track.id for track in result.tracks] == [
        "mock-track-one",
        "mock-track-two",
    ]
    assert [album.id for album in result.albums] == [ALBUM.id]
    assert [artist.id for artist in result.artists] == [ARTIST.id]
    assert result.playlists == []


def test_search_is_case_insensitive_and_matches_nothing(plugin):
    assert [track.id for track in plugin.search.tracks("TRACK TWO").items] == [
        "mock-track-two"
    ]
    assert plugin.search.all("no such thing").tracks == []
    assert plugin.search.albums("no such thing").items == []


def test_detail_pages(plugin):
    assert plugin.album.get_album(ALBUM.id) is ALBUM
    assert [track.name for track in plugin.album.tracks(ALBUM.id).items] == [
        "Mock Track One",
        "Mock Track Two",
    ]
    assert plugin.artist.get_artist(ARTIST.id) is ARTIST
    assert [track.id for track in plugin.artist.top_tracks(ARTIST.id).items] == [
        track.id for track in TRACKS
    ]
    assert [album.id for album in plugin.artist.albums(ARTIST.id).items] == [ALBUM.id]
    assert plugin.artist.related(ARTIST.id).items == []
    assert plugin.track.get_track("mock-track-one") is TRACKS[0]


def test_unknown_ids_are_not_found(plugin):
    for call in (
        lambda: plugin.album.get_album("nope"),
        lambda: plugin.album.tracks("nope"),
        lambda: plugin.artist.get_artist("nope"),
        lambda: plugin.track.get_track("nope"),
    ):
        with pytest.raises(NotFoundError):
            call()


def test_pages_are_stable(plugin):
    first = plugin.search.all("mock").to_dict()
    second = MockMetadataPlugin().search.all("mock").to_dict()

    assert first == second
    assert plugin.browse.sections().to_dict() == plugin.browse.sections().to_dict()


def test_no_remote_images():
    assert ARTIST.images == []
    assert ALBUM.images == []


def test_account_domains_are_unsupported(plugin):
    for domain in ("auth", "user", "listen", "playlist"):
        with pytest.raises(NotImplementedError):
            getattr(plugin, domain)


def test_stateful_methods_are_unsupported(plugin):
    for call in (
        lambda: plugin.search.playlists("mock"),
        lambda: plugin.album.save([ALBUM.id]),
        lambda: plugin.album.unsave([ALBUM.id]),
        lambda: plugin.artist.save([ARTIST.id]),
        lambda: plugin.track.save(["mock-track-one"]),
        lambda: plugin.track.radio("mock-track-one"),
    ):
        with pytest.raises(NotImplementedError):
            call()


def test_sources_import_no_network_module():
    forbidden = {"socket", "ssl", "urllib", "http", "requests", "httpx", "aiohttp"}
    for source in (ROOT / "src").glob("*.py"):
        tree = ast.parse(source.read_text(encoding="utf-8"))
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module.split(".")[0])
        assert not (imported & forbidden), f"{source.name} imports {imported & forbidden}"


def test_catalog_only_exposes_tracks_of_the_seeded_album():
    assert [track.album.id for track in TRACKS] == [ALBUM.id] * len(TRACKS)
    assert all(isinstance(track, Track) for track in TRACKS)
