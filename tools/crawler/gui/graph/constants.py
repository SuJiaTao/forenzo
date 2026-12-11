from typing import Final

from tools.crawler.gui.shared.constants import INFO_COLOR, OUTLINE_COLOR

SPRING_LENGTH: Final = 90.0
SPRING_STIFFNESS: Final = 0.04
REPULSION: Final = 6000.0
CENTERING: Final = 0.002
DAMPING: Final = 0.85
MIN_DISTANCE: Final = 5.0
EPSILON: Final = 1e-9
START_TEMPERATURE: Final = 30.0
COOLING: Final = 0.985
MIN_TEMPERATURE: Final = 0.2
SPAWN_JITTER: Final = 15.0
TICK_MS: Final = 16

NODE_RADIUS: Final = 7.0
NODE_OUTLINE_COLOR: Final = OUTLINE_COLOR
NODE_OUTLINE_WIDTH: Final = 1.5
DM_OUTLINE_COLOR: Final = INFO_COLOR
DM_OUTLINE_WIDTH: Final = 2.5
LABEL_FONT_POINTS: Final = 8
LABEL_OFFSET: Final = (9.0, -7.0)
EDGE_COLOR: Final = OUTLINE_COLOR
EDGE_WIDTH: Final = 1.0
EDGE_Z: Final = -1.0
EDGE_BOUNDS_MARGIN: Final = 2.0
SCENE_EXTENT: Final = 5000.0
ZOOM_STEP: Final = 1.15
TOOLTIP_FORMAT: Final = "{url}\ndepth {depth} · via {via}\nstatus: {status}\nsoftware: {software}\n{reason}"
