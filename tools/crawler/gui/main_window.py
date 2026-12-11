import logging
from collections import Counter
from typing import override

from PySide6.QtCore import Qt
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QHBoxLayout, QLabel, QMainWindow, QProgressBar, QPushButton, QSplitter, QVBoxLayout, QWidget

from tools.crawler.core.model import CrawlConfig, CrawlFn
from tools.crawler.gui.constants import (
    CLOSE_TIMEOUT_MS,
    FAILED_TEXT,
    GRAPH_SPLITTER_SIZES,
    LOGGER_NAME,
    MAIN_SPLITTER_SIZES,
    PROGRESS_FORMAT,
    START_BUTTON_TEXT,
    START_BUTTON_WIDTH,
    SUMMARY_FORMAT,
    WINDOW_SIZE,
    WINDOW_TITLE,
)
from tools.crawler.gui.graph.scene import GraphScene
from tools.crawler.gui.graph.view import GraphView
from tools.crawler.gui.log_panel.panel import LogPanel
from tools.crawler.gui.node_table.panel import NodeTable
from tools.crawler.gui.shared.background_task import BackgroundTask
from tools.crawler.gui.shared.constants import HEADER_HEIGHT, LAYOUT_GAP
from tools.crawler.shared.model import CrawlEvent, CrawlFinished, FetchStatus, NodeFetched


class MainWindow(QMainWindow):
    def __init__(self, crawl_fn: CrawlFn, config: CrawlConfig) -> None:
        super().__init__()
        self.setWindowTitle(WINDOW_TITLE)
        self.resize(*WINDOW_SIZE)
        self._statuses: Counter[FetchStatus] = Counter()
        self._dropped = 0
        self._task = BackgroundTask(lambda: crawl_fn(config))
        self._scene = GraphScene(config.node_cap)
        self._table = NodeTable()
        self._log = LogPanel()
        self._log.attach(logging.getLogger(LOGGER_NAME))

        self._start_button = QPushButton(START_BUTTON_TEXT)
        self._start_button.setFixedSize(START_BUTTON_WIDTH, HEADER_HEIGHT)
        self._progress = QProgressBar()
        self._progress.setRange(0, config.node_cap)
        self._progress.setValue(0)
        self._progress.setFormat(PROGRESS_FORMAT)
        self._progress.setFixedHeight(HEADER_HEIGHT)
        self._summary = QLabel()

        header = QHBoxLayout()
        header.setSpacing(LAYOUT_GAP)
        header.addWidget(self._start_button)
        header.addWidget(self._progress, 1)
        header.addWidget(self._summary, 1)

        graph_split = QSplitter(Qt.Orientation.Vertical)
        graph_split.addWidget(GraphView(self._scene))
        graph_split.addWidget(self._log)
        graph_split.setSizes(list(GRAPH_SPLITTER_SIZES))
        main_split = QSplitter(Qt.Orientation.Horizontal)
        main_split.addWidget(self._table)
        main_split.addWidget(graph_split)
        main_split.setSizes(list(MAIN_SPLITTER_SIZES))
        for splitter in (graph_split, main_split):
            splitter.setHandleWidth(LAYOUT_GAP)

        root = QWidget()
        layout = QVBoxLayout(root)
        layout.setContentsMargins(LAYOUT_GAP, LAYOUT_GAP, LAYOUT_GAP, LAYOUT_GAP)
        layout.setSpacing(LAYOUT_GAP)
        layout.addLayout(header)
        layout.addWidget(main_split, 1)
        self.setCentralWidget(root)

        self._start_button.clicked.connect(self._start)
        self._task.progressed.connect(self._on_event)
        self._task.failed.connect(self._on_failed)

    def _start(self) -> None:
        self._start_button.setEnabled(False)
        self._task.start()

    def _on_failed(self, _traceback: str) -> None:
        self._summary.setText(FAILED_TEXT)

    def _on_event(self, event: CrawlEvent) -> None:
        self._scene.apply(event)
        self._table.apply(event)
        match event:
            case NodeFetched():
                self._statuses[event.status] += 1
            case CrawlFinished():
                self._dropped = event.dropped_by_cap
                self._progress.setMaximum(event.node_count)
            case _:
                pass
        self._progress.setValue(self._statuses.total())
        self._summary.setText(
            SUMMARY_FORMAT.format(
                nodes=self._table.rowCount(),
                ok=self._statuses[FetchStatus.OK],
                partial=self._statuses[FetchStatus.PARTIAL],
                refused=self._statuses[FetchStatus.REFUSED],
                gave_up=self._statuses[FetchStatus.GAVE_UP],
                dropped=self._dropped,
            )
        )

    @override
    def closeEvent(self, event: QCloseEvent) -> None:
        self._task.stop(CLOSE_TIMEOUT_MS)
        self._log.detach(logging.getLogger(LOGGER_NAME))
        super().closeEvent(event)
