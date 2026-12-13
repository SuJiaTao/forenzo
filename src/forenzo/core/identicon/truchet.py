from typing import Final, override

from forenzo.core.identicon.constants import CORNER_OFFSETS, CORNER_START_DEGREES, GRID_SIZE, QUARTER_DEGREES
from forenzo.core.identicon.derive import derive_identicon_spec, get_wrapped_corners
from forenzo.core.identicon.model import FilledPie, FilledPolygon, IdenticonDrawing, IdenticonShape
from forenzo.core.identicon.style import IdenticonStyle


class TruchetIdenticonStyle(IdenticonStyle):
    @override
    def derive_identicon_drawing(self, seed: bytes) -> IdenticonDrawing:
        spec = derive_identicon_spec(seed)
        tile_size = 1 / GRID_SIZE
        bands: list[IdenticonShape] = []
        discs: list[IdenticonShape] = []
        for index, tile in enumerate(spec.tiles):
            row, column = divmod(index, GRID_SIZE)
            left, top = column * tile_size, row * tile_size
            right, bottom = left + tile_size, top + tile_size
            bands.append(FilledPolygon(((left, top), (right, top), (right, bottom), (left, bottom)), tile.band))
            for corner, color in zip(get_wrapped_corners(flipped=tile.flipped), tile.discs, strict=True):
                offset_x, offset_y = CORNER_OFFSETS[corner]
                center = (left + offset_x * tile_size, top + offset_y * tile_size)
                discs.append(FilledPie(center, tile_size / 2, CORNER_START_DEGREES[corner], QUARTER_DEGREES, color))
        return IdenticonDrawing(spec.base, (*bands, *discs))


TRUCHET_IDENTICON_STYLE: Final = TruchetIdenticonStyle()
