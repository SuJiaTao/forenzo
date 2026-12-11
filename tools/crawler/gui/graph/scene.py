from typing import override

from PySide6.QtCore import QLineF, QPointF, QRectF, QTimer
from PySide6.QtGui import QBrush, QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QGraphicsEllipseItem,
    QGraphicsItem,
    QGraphicsScene,
    QGraphicsSimpleTextItem,
    QStyleOptionGraphicsItem,
    QWidget,
)

from tools.crawler.gui.graph.constants import (
    DM_OUTLINE_COLOR,
    DM_OUTLINE_WIDTH,
    EDGE_BOUNDS_MARGIN,
    EDGE_COLOR,
    EDGE_WIDTH,
    EDGE_Z,
    LABEL_FONT_POINTS,
    LABEL_OFFSET,
    NODE_OUTLINE_COLOR,
    NODE_OUTLINE_WIDTH,
    NODE_RADIUS,
    TICK_MS,
    TOOLTIP_FORMAT,
)
from tools.crawler.gui.graph.layout import FloatArray
from tools.crawler.gui.graph.model import GraphModel
from tools.crawler.gui.shared.constants import STATUS_FILL_COLORS, STATUS_TEXT, VIA_TEXT
from tools.crawler.shared.model import CrawlEvent, ListKind, NodeDiscovered, NodeFetched, NodeInfoFetched


class _EdgeLayer(QGraphicsItem):
    def __init__(self) -> None:
        super().__init__()
        self._lines: list[QLineF] = []
        self._bounds = QRectF()
        self._pen = QPen(QColor(EDGE_COLOR), EDGE_WIDTH)
        self._pen.setCosmetic(True)
        self.setZValue(EDGE_Z)

    def set_segments(self, segments: FloatArray) -> None:
        self.prepareGeometryChange()
        self._lines = [QLineF(a[0], a[1], b[0], b[1]) for a, b in segments.tolist()]
        if not self._lines:
            self._bounds = QRectF()
            return
        points = segments.reshape(-1, 2)
        low, high = points.min(axis=0).tolist(), points.max(axis=0).tolist()
        margin = EDGE_BOUNDS_MARGIN
        self._bounds = QRectF(QPointF(*low), QPointF(*high)).adjusted(-margin, -margin, margin, margin)

    @override
    def boundingRect(self) -> QRectF:
        return self._bounds

    @override
    def paint(self, painter: QPainter, option: QStyleOptionGraphicsItem, widget: QWidget | None = None) -> None:
        painter.setPen(self._pen)
        painter.drawLines(self._lines)


class _NodeItem(QGraphicsEllipseItem):
    def __init__(self, event: NodeDiscovered) -> None:
        super().__init__(-NODE_RADIUS, -NODE_RADIUS, 2 * NODE_RADIUS, 2 * NODE_RADIUS)
        self._discovered = event
        self._fetched: NodeFetched | None = None
        self._software: str | None = None
        is_dm = event.via is ListKind.DM_RELAY_LIST
        pen = QPen(QColor(DM_OUTLINE_COLOR if is_dm else NODE_OUTLINE_COLOR), DM_OUTLINE_WIDTH if is_dm else NODE_OUTLINE_WIDTH)
        pen.setCosmetic(True)
        self.setPen(pen)
        label = QGraphicsSimpleTextItem(event.url.split("://", 1)[-1], self)
        font = label.font()
        font.setPointSize(LABEL_FONT_POINTS)
        label.setFont(font)
        label.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations)
        label.setPos(*LABEL_OFFSET)
        self._refresh()

    def set_fetched(self, event: NodeFetched) -> None:
        self._fetched = event
        self._refresh()

    def set_software(self, software: str | None) -> None:
        self._software = software
        self._refresh()

    def _refresh(self) -> None:
        status = self._fetched.status if self._fetched else None
        self.setBrush(QBrush(QColor(STATUS_FILL_COLORS[status])))
        self.setToolTip(
            TOOLTIP_FORMAT.format(
                url=self._discovered.url,
                depth=self._discovered.depth,
                via=VIA_TEXT[self._discovered.via],
                status=STATUS_TEXT[status],
                software=self._software or "-",
                reason=(self._fetched.reason if self._fetched else None) or "",
            )
        )


class GraphScene(QGraphicsScene):
    def __init__(self, capacity: int) -> None:
        super().__init__()
        self._model = GraphModel(capacity)
        self._nodes: list[_NodeItem] = []
        self._edges = _EdgeLayer()
        self.addItem(self._edges)
        self._timer = QTimer(self)
        self._timer.setInterval(TICK_MS)
        self._timer.timeout.connect(self._tick)

    def apply(self, event: CrawlEvent) -> None:
        match event:
            case NodeDiscovered():
                self._model.add(event.url, event.parent)
                node = _NodeItem(event)
                self.addItem(node)
                self._nodes.append(node)
                self._sync()
                self._timer.start()
            case NodeFetched():
                self._nodes[self._model.index_of(event.url)].set_fetched(event)
            case NodeInfoFetched():
                self._nodes[self._model.index_of(event.url)].set_software(event.info.software if event.info else None)
            case _:
                pass

    def _tick(self) -> None:
        if not self._model.step():
            self._timer.stop()
        self._sync()

    def _sync(self) -> None:
        positions = self._model.positions
        for node, (x, y) in zip(self._nodes, positions.tolist(), strict=True):
            node.setPos(x, y)
        self._edges.set_segments(positions[self._model.edges])
