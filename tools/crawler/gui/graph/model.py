import numpy as np

from tools.crawler.gui.graph import layout
from tools.crawler.gui.graph.constants import COOLING, MIN_TEMPERATURE, SPAWN_JITTER, START_TEMPERATURE
from tools.crawler.gui.graph.layout import FloatArray, IntArray
from tools.crawler.shared.model import RelayUrl


class GraphModel:
    def __init__(self, capacity: int) -> None:
        self._positions: FloatArray = np.zeros((capacity, 2))
        self._velocities: FloatArray = np.zeros((capacity, 2))
        self._edges: IntArray = np.zeros((capacity, 2), dtype=np.intp)
        self._index: dict[RelayUrl, int] = {}
        self._edge_count = 0
        self._temperature = 0.0
        self._rng = np.random.default_rng()

    @property
    def positions(self) -> FloatArray:
        return self._positions[: len(self._index)]

    @property
    def edges(self) -> IntArray:
        return self._edges[: self._edge_count]

    def index_of(self, url: RelayUrl) -> int:
        return self._index[url]

    def add(self, url: RelayUrl, parent: RelayUrl | None) -> None:
        index = len(self._index)
        origin = self._positions[self._index[parent]] if parent is not None else np.zeros(2)
        self._positions[index] = origin + self._rng.normal(0.0, SPAWN_JITTER, 2)
        if parent is not None:
            self._edges[self._edge_count] = (self._index[parent], index)
            self._edge_count += 1
        self._index[url] = index
        self._temperature = START_TEMPERATURE

    def step(self) -> bool:
        if self._temperature < MIN_TEMPERATURE:
            return False
        count = len(self._index)
        layout.step(self._positions[:count], self._velocities[:count], self.edges, self._temperature)
        self._temperature *= COOLING
        return True
