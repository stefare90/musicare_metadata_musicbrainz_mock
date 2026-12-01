"""Mock metadata plugin: fixed offline pages and no account.

The real MusicBrainz plugin covers the authenticated branch (token, ``me``, ``listen``);
this one covers the opposite: it implements no ``IAuth``/``IUser``/``IListen``/``IPlaylist``,
so the runtime answers ``unsupported`` and the host hides the account UI.
"""

from typing import List, Sequence, TypeVar

from musicare_metadata_plugin_sdk import (
    Album,
    AlbumType,
    Artist,
    BaseMetadataPlugin,
    IAlbum,
    IArtist,
    IBrowse,
    ISearch,
    ITrack,
    NotFoundError,
    PaginatedResult,
    SearchCategory,
    SearchResponse,
    Section,
    Track,
)

PLUGIN_ID = "org.musicare.metadata.mock"
PLUGIN_NAME = "Mock Metadata"
PLUGIN_VERSION = "0.1.0"

_SITE = "https://mock.invalid"

ARTIST = Artist(
    id="mock-artist",
    name="Mock Artist",
    external_uri=f"{_SITE}/artist/mock-artist",
    genres=["Mock"],
)

ALBUM = Album(
    id="mock-album",
    name="Mock Album",
    artists=[ARTIST],
    release_date="2026-01-01",
    external_uri=f"{_SITE}/album/mock-album",
    total_tracks=2,
    album_type=AlbumType.ALBUM,
)

TRACKS = [
    Track(
        id="mock-track-one",
        name="Mock Track One",
        external_uri=f"{_SITE}/track/mock-track-one",
        artists=[ARTIST],
        album=ALBUM,
        duration_ms=120_000,
    ),
    Track(
        id="mock-track-two",
        name="Mock Track Two",
        external_uri=f"{_SITE}/track/mock-track-two",
        artists=[ARTIST],
        album=ALBUM,
        duration_ms=180_000,
    ),
]

T = TypeVar("T")


def _page(items: Sequence[T], offset: int, limit: int) -> PaginatedResult[T]:
    return PaginatedResult(
        items=list(items[offset : offset + limit]),
        total=len(items),
        offset=offset,
        limit=limit,
    )


def _matching(items: Sequence[T], query: str) -> List[T]:
    needle = query.strip().casefold()
    return [item for item in items if needle in item.name.casefold()]


def _find(items: Sequence[T], id: str, label: str) -> T:
    for item in items:
        if item.id == id:
            return item
    raise NotFoundError(f"unknown {label} {id!r}")


class _Browse(IBrowse):
    _SECTIONS = (
        Section(id="mock-artists", title="Mock Artists", description="Fixed artist"),
        Section(id="mock-albums", title="Mock Albums", description="Fixed album"),
    )

    def sections(self, offset: int = 0, limit: int = 20) -> PaginatedResult[Section]:
        return _page(self._SECTIONS, offset, limit)

    def section_items(
        self, id: str, offset: int = 0, limit: int = 20
    ) -> PaginatedResult:
        if id == "mock-artists":
            return _page([ARTIST], offset, limit)
        if id == "mock-albums":
            return _page([ALBUM], offset, limit)
        raise NotFoundError(f"unknown section {id!r}")


class _Search(ISearch):
    def chips(self) -> List[SearchCategory]:
        return [SearchCategory.TRACKS, SearchCategory.ALBUMS, SearchCategory.ARTISTS]

    def all(self, query: str) -> SearchResponse:
        return SearchResponse(
            albums=self.albums(query).items,
            artists=self.artists(query).items,
            playlists=[],
            tracks=self.tracks(query).items,
        )

    def tracks(
        self, query: str, offset: int = 0, limit: int = 20
    ) -> PaginatedResult[Track]:
        return _page(_matching(TRACKS, query), offset, limit)

    def albums(
        self, query: str, offset: int = 0, limit: int = 20
    ) -> PaginatedResult[Album]:
        return _page(_matching([ALBUM], query), offset, limit)

    def artists(
        self, query: str, offset: int = 0, limit: int = 20
    ) -> PaginatedResult[Artist]:
        return _page(_matching([ARTIST], query), offset, limit)


class _Album(IAlbum):
    def get_album(self, id: str) -> Album:
        return _find([ALBUM], id, "album")

    def tracks(
        self, id: str, offset: int = 0, limit: int = 20
    ) -> PaginatedResult[Track]:
        _find([ALBUM], id, "album")
        return _page(TRACKS, offset, limit)


class _Artist(IArtist):
    def get_artist(self, id: str) -> Artist:
        return _find([ARTIST], id, "artist")

    def top_tracks(
        self, id: str, offset: int = 0, limit: int = 20
    ) -> PaginatedResult[Track]:
        _find([ARTIST], id, "artist")
        return _page(TRACKS, offset, limit)

    def albums(
        self, id: str, offset: int = 0, limit: int = 20
    ) -> PaginatedResult[Album]:
        _find([ARTIST], id, "artist")
        return _page([ALBUM], offset, limit)

    def related(
        self, id: str, offset: int = 0, limit: int = 20
    ) -> PaginatedResult[Artist]:
        _find([ARTIST], id, "artist")
        return _page([], offset, limit)


class _Track(ITrack):
    def get_track(self, id: str) -> Track:
        return _find(TRACKS, id, "track")


class MockMetadataPlugin(BaseMetadataPlugin):
    def __init__(self) -> None:
        self._browse = _Browse()
        self._search = _Search()
        self._album = _Album()
        self._artist = _Artist()
        self._track = _Track()

    @property
    def id(self) -> str:
        return PLUGIN_ID

    @property
    def name(self) -> str:
        return PLUGIN_NAME

    @property
    def version(self) -> str:
        return PLUGIN_VERSION

    @property
    def browse(self) -> IBrowse:
        return self._browse

    @property
    def search(self) -> ISearch:
        return self._search

    @property
    def album(self) -> IAlbum:
        return self._album

    @property
    def artist(self) -> IArtist:
        return self._artist

    @property
    def track(self) -> ITrack:
        return self._track
