import hashlib
from typing import Final

from forenzo.core.shared.model import HsvColor
from forenzo.gui.identicon.constants import (
    GRID_SIZE,
    HUE_JITTER,
    HUE_JITTER_BYTE,
    HUE_RANGE,
    HUE_SLICE,
    JITTERED_VALUE_MAX,
    JITTERED_VALUE_MIN,
    PATTERN_SLICE,
    PUBKEY_LENGTH,
    SATURATION_LEVELS,
    SATURATION_MAX,
    SATURATION_MIN,
    SHADE_BYTE,
    VALUE_JITTER,
    VALUE_JITTER_BYTE,
    VALUE_LEVELS,
    VALUE_MAX,
    VALUE_MIN,
)
from forenzo.gui.identicon.model import IdenticonSpec, IdenticonTile, TileCorner

_SLOTS_PER_TILE: Final = 5
_BAND_SLOT: Final = 4
_RIGHT_EDGE_PAIRS: Final = ((TileCorner.TOP_RIGHT, TileCorner.TOP_LEFT), (TileCorner.BOTTOM_RIGHT, TileCorner.BOTTOM_LEFT))
_BOTTOM_EDGE_PAIRS: Final = ((TileCorner.BOTTOM_LEFT, TileCorner.TOP_LEFT), (TileCorner.BOTTOM_RIGHT, TileCorner.TOP_RIGHT))

type _EdgePairs = tuple[tuple[TileCorner, TileCorner], ...]


def derive_identicon_spec(pubkey: bytes) -> IdenticonSpec:
    if len(pubkey) != PUBKEY_LENGTH:
        raise ValueError(f"pubkey must be {PUBKEY_LENGTH} bytes, got {len(pubkey)}")
    digest = hashlib.sha256(pubkey).digest()
    base = _derive_base_color(digest)
    flips = _derive_tile_flips(digest)
    roots = _find_region_roots(flips)
    foreground_roots = {root for region, root in enumerate(roots) if _is_foreground_region(flips, region)}
    root_colors = {root: _jitter_region_color(digest, base, rank) for rank, root in enumerate(sorted(foreground_roots))}
    return IdenticonSpec(base=base, tiles=tuple(_build_identicon_tile(flips, roots, root_colors, index) for index in range(len(flips))))


def get_wrapped_corners(*, flipped: bool) -> tuple[TileCorner, TileCorner]:
    if flipped:
        return TileCorner.TOP_RIGHT, TileCorner.BOTTOM_LEFT
    return TileCorner.TOP_LEFT, TileCorner.BOTTOM_RIGHT


def _derive_base_color(digest: bytes) -> HsvColor:
    shade = digest[SHADE_BYTE]
    hue = int.from_bytes(digest[HUE_SLICE]) / HUE_RANGE
    saturation = SATURATION_MIN + (shade >> 4) / SATURATION_LEVELS * (SATURATION_MAX - SATURATION_MIN)
    value = VALUE_MIN + ((shade >> 2) & 0b11) / VALUE_LEVELS * (VALUE_MAX - VALUE_MIN)
    return HsvColor(hue=hue, saturation=saturation, value=value)


def _derive_tile_flips(digest: bytes) -> tuple[bool, ...]:
    pattern = int.from_bytes(digest[PATTERN_SLICE])
    count = GRID_SIZE * GRID_SIZE
    return tuple(bool((pattern >> (count - 1 - index)) & 1) for index in range(count))


def _find_corner_region(flips: tuple[bool, ...], tile_index: int, corner: TileCorner) -> int:
    slot = corner if corner in get_wrapped_corners(flipped=flips[tile_index]) else _BAND_SLOT
    return tile_index * _SLOTS_PER_TILE + slot


def _find_region_roots(flips: tuple[bool, ...]) -> list[int]:
    parents = list(range(len(flips) * _SLOTS_PER_TILE))
    for tile_index in range(len(flips)):
        row, column = divmod(tile_index, GRID_SIZE)
        if column + 1 < GRID_SIZE:
            _join_tile_edge(parents, flips, (tile_index, tile_index + 1), _RIGHT_EDGE_PAIRS)
        if row + 1 < GRID_SIZE:
            _join_tile_edge(parents, flips, (tile_index, tile_index + GRID_SIZE), _BOTTOM_EDGE_PAIRS)
    return [_find_root(parents, region) for region in range(len(parents))]


def _join_tile_edge(parents: list[int], flips: tuple[bool, ...], tiles: tuple[int, int], pairs: _EdgePairs) -> None:
    for corner, neighbour_corner in pairs:
        root = _find_root(parents, _find_corner_region(flips, tiles[0], corner))
        neighbour_root = _find_root(parents, _find_corner_region(flips, tiles[1], neighbour_corner))
        parents[max(root, neighbour_root)] = min(root, neighbour_root)


def _find_root(parents: list[int], region: int) -> int:
    while parents[region] != region:
        region = parents[region]
    return region


def _is_foreground_region(flips: tuple[bool, ...], region: int) -> bool:
    tile_index, slot = divmod(region, _SLOTS_PER_TILE)
    row, column = divmod(tile_index, GRID_SIZE)
    disc_is_foreground = (row + column + flips[tile_index]) % 2 == 1
    return not disc_is_foreground if slot == _BAND_SLOT else disc_is_foreground


def _jitter_region_color(digest: bytes, base: HsvColor, rank: int) -> HsvColor:
    jitter = hashlib.sha256(digest + bytes([rank])).digest()
    hue = (base.hue + _scale_jitter_byte(jitter[HUE_JITTER_BYTE]) * HUE_JITTER) % 1.0
    value = base.value + _scale_jitter_byte(jitter[VALUE_JITTER_BYTE]) * VALUE_JITTER
    return HsvColor(hue=hue, saturation=base.saturation, value=min(JITTERED_VALUE_MAX, max(JITTERED_VALUE_MIN, value)))


def _scale_jitter_byte(byte: int) -> float:
    return byte / 255 * 2 - 1


def _build_identicon_tile(flips: tuple[bool, ...], roots: list[int], root_colors: dict[int, HsvColor], tile_index: int) -> IdenticonTile:
    flipped = flips[tile_index]
    first, second = get_wrapped_corners(flipped=flipped)
    return IdenticonTile(
        flipped=flipped,
        band=root_colors.get(roots[tile_index * _SLOTS_PER_TILE + _BAND_SLOT]),
        discs=(
            root_colors.get(roots[_find_corner_region(flips, tile_index, first)]),
            root_colors.get(roots[_find_corner_region(flips, tile_index, second)]),
        ),
    )
