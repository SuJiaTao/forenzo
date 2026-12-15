import argparse
import hashlib
import json
import logging
import sys
import time
from pathlib import Path
from typing import Final

import nostr_sdk as ns
from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QColor, QImage, QPainter, QPalette
from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QLineEdit, QListView, QTabWidget, QVBoxLayout, QWidget

from forenzo.core.fetch.model import FetchedEvent
from forenzo.core.relays.index import RelayIndex
from forenzo.core.relays.model import FetchStatus, RelayCheck, RelayInfo, RelayRecord, RelayUrl
from forenzo.core.relays.usability import build_default_usability_rules
from forenzo.core.shared.keys import EventIdHex, PubkeyHex
from forenzo.core.users.model import UserRecord
from forenzo.gui.app.constants import FEED_TAB_TITLE, RELAYS_TAB_TITLE, USERS_TAB_TITLE
from forenzo.gui.app.log_panel.panel import LogPanel
from forenzo.gui.feed.constants import FEED_CARD_WIDTH
from forenzo.gui.feed.feed_card import FeedCard
from forenzo.gui.media.fetcher import MediaFetcher
from forenzo.gui.relays.relay_list.constants import RELAY_ICON_SIZE, RELAY_ITEM_SPACING
from forenzo.gui.relays.relay_list.delegate import RelayItemDelegate
from forenzo.gui.relays.relay_list.model import RelayListModel
from forenzo.gui.relays.relay_list.title import RelayListTitle
from forenzo.gui.relays.relay_strip import RelayLabel
from forenzo.gui.stores.images import ImageStore, install_image_store
from forenzo.gui.stores.relays import RelayStore
from forenzo.gui.theme.constants import LAYOUT_GAP
from forenzo.gui.theme.current import install_theme
from forenzo.gui.theme.model import Theme
from forenzo.gui.theme.style_sheet import build_app_style_sheet
from forenzo.gui.users.user_card import UserCard
from forenzo.gui.widgets.card import Card
from forenzo.gui.widgets.card_pager import CardPager
from forenzo.gui.widgets.constants import COLLECT_BUTTON_TEXT, FILTER_BOX_WIDTH
from forenzo.gui.widgets.header_button import HeaderButton

_SCENE_SIZE: Final = QSize(1180, 820)
_RELAY_LIST_WIDTH: Final = 260
_LOG_HEIGHT: Final = 110
_SETTLE_MS: Final = 800
_SAMPLE_LOGGER: Final = "forenzo.preview"
_BASE_FIELD: Final = "base"
_USER_KEY: Final = "user"
_RELAY_URLS: Final = (
    RelayUrl("wss://relay.example.invalid"),
    RelayUrl("wss://nos.example.invalid"),
    RelayUrl("wss://paid.example.invalid"),
    RelayUrl("wss://pending.example.invalid"),
    RelayUrl("wss://broken.example.invalid"),
)
_NOTES: Final = (
    ("alice", "Testing the new turquoise palette. Does this read well at night?", "forenzo"),
    ("bob", "Long note to check wrapping: " + "lorem ipsum dolor sit amet " * 8, None),
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Render themed preview scenes with the real widgets.")
    commands = parser.add_subparsers(dest="command", required=True)
    render = commands.add_parser("render", help="render one theme to a PNG")
    render.add_argument("theme_json")
    render.add_argument("output", type=Path)
    stitch = commands.add_parser("stitch", help="place PNGs side by side")
    stitch.add_argument("output", type=Path)
    stitch.add_argument("inputs", type=Path, nargs="+")
    arguments = parser.parse_args()
    if arguments.command == "render":
        fields: dict[str, str] = json.loads(arguments.theme_json)
        base = fields.pop(_BASE_FIELD, None)
        return _render_theme_preview(Theme(**fields), base, arguments.output)
    return _stitch_preview_images(arguments.output, arguments.inputs)


def _render_theme_preview(theme: Theme, base: str | None, output: Path) -> int:
    install_theme(theme)
    app = QApplication(sys.argv)
    install_image_store(ImageStore())
    app.setStyle("Fusion")
    palette = QPalette(QColor(theme.control), QColor(theme.window))
    if base is not None:
        palette.setColor(QPalette.ColorRole.Base, QColor(base))
    app.setPalette(palette)
    app.setStyleSheet(build_app_style_sheet(theme))
    scene = _build_preview_scene()
    scene.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    scene.resize(_SCENE_SIZE)
    scene.show()
    _log_sample_lines(scene.findChild(LogPanel))
    QTimer.singleShot(_SETTLE_MS, app.quit)
    app.exec()
    return 0 if scene.grab().save(str(output)) else 1


def _build_preview_scene() -> QWidget:
    tabs = QTabWidget()
    page = QWidget()
    tabs.addTab(QWidget(), RELAYS_TAB_TITLE)
    tabs.addTab(QWidget(), USERS_TAB_TITLE)
    tabs.addTab(page, FEED_TAB_TITLE)
    tabs.setCurrentWidget(page)
    filter_box = QLineEdit()
    filter_box.setPlaceholderText("filter")
    filter_box.setFixedWidth(FILTER_BOX_WIDTH)
    header = QHBoxLayout()
    header.addWidget(HeaderButton(COLLECT_BUTTON_TEXT))
    header.addWidget(QLabel("3 notes · searching…"))
    header.addStretch(1)
    header.addWidget(filter_box)
    body = QHBoxLayout()
    body.setSpacing(LAYOUT_GAP)
    body.addWidget(_build_relay_list(page), 0)
    body.addWidget(_build_card_pager(page), 1)
    log_panel = LogPanel()
    log_panel.setFixedHeight(_LOG_HEIGHT)
    layout = QVBoxLayout(page)
    layout.setContentsMargins(LAYOUT_GAP, LAYOUT_GAP, LAYOUT_GAP, LAYOUT_GAP)
    layout.setSpacing(LAYOUT_GAP)
    layout.addLayout(header)
    layout.addLayout(body, 1)
    layout.addWidget(log_panel)
    return tabs


def _build_relay_list(parent: QWidget) -> QWidget:
    relays = RelayStore(RelayIndex(build_default_usability_rules()))
    relays.apply_relay_records(_build_sample_relay_records())
    model = RelayListModel(relays, parent.devicePixelRatioF(), parent)
    view = QListView()
    view.setUniformItemSizes(True)
    view.setSpacing(RELAY_ITEM_SPACING)
    view.setIconSize(QSize(RELAY_ICON_SIZE, RELAY_ICON_SIZE))
    view.setItemDelegate(RelayItemDelegate(view))
    view.setModel(model)
    view.setCurrentIndex(model.index(0))
    relay_list = QWidget()
    relay_list.setFixedWidth(_RELAY_LIST_WIDTH)
    layout = QVBoxLayout(relay_list)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(LAYOUT_GAP)
    layout.addWidget(RelayListTitle(model))
    layout.addWidget(view, 1)
    return relay_list


def _build_sample_relay_records() -> list[RelayRecord]:
    now = int(time.time())
    names = ("Example relay", "Nos", "Paid relay", None, None)
    statuses = (FetchStatus.OK, FetchStatus.OK, FetchStatus.OK, None, FetchStatus.REFUSED)
    records: list[RelayRecord] = []
    for url, name, status in zip(_RELAY_URLS, names, statuses, strict=True):
        check = None if status is None else RelayCheck(now, status, 100, 1, None, auth_challenged=False)
        info = (
            None
            if name is None
            else RelayInfo(
                name=name,
                software=None,
                supported_nips=(1, 11),
                auth_required=False,
                payment_required=name == "Paid relay",
                restricted_writes=False,
                min_pow_difficulty=0,
                raw_json="{}",
            )
        )
        records.append(RelayRecord(url, now, 1, None, None, check, info))
    return records


def _build_card_pager(parent: QWidget) -> QWidget:
    fetcher = MediaFetcher(parent)
    events = {EventIdHex(_derive_sample_hex(f"note-{index}")): _build_sample_event(index) for index in range(len(_NOTES))}

    def build_card(key: str) -> Card:
        if key == _USER_KEY:
            return UserCard(_build_sample_user_record(), fetcher, _describe_sample_relay)
        event, name = events[EventIdHex(key)]
        return FeedCard(event, name, _describe_sample_relay)

    pager = CardPager[str](
        build_card, FEED_CARD_WIDTH, max_columns=1, card_alignment=Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter, extendable=True
    )
    pager.show_page_keys([_USER_KEY, *events])
    return pager


def _build_sample_event(index: int) -> tuple[FetchedEvent, str]:
    name, content, client = _NOTES[index]
    event_id = EventIdHex(_derive_sample_hex(f"note-{index}"))
    author = PubkeyHex(_derive_sample_pubkey(name))
    tags = [["client", client]] if client else []
    raw_json = json.dumps(
        {
            "id": event_id,
            "pubkey": author,
            "created_at": int(time.time()) - 600 * (index + 1),
            "kind": 1,
            "tags": tags,
            "content": content,
            "sig": "0" * 128,
        }
    )
    return FetchedEvent(event_id, author, _RELAY_URLS[index], raw_json), name


def _build_sample_user_record() -> UserRecord:
    profile = {
        "name": "carol",
        "about": "Sample profile for the theme preview.",
        "website": "https://example.invalid",
        "picture": "https://example.invalid/a.png",
    }
    now = time.time()
    pubkey = PubkeyHex(_derive_sample_pubkey("carol"))
    event: dict[str, object] = {
        "id": _derive_sample_hex("profile"),
        "pubkey": pubkey,
        "created_at": int(now),
        "kind": 0,
        "tags": [],
        "content": json.dumps(profile),
        "sig": "0" * 128,
    }
    return UserRecord(pubkey, json.dumps(event), int(now), list(_RELAY_URLS[:3]), now, now, 3)


def _describe_sample_relay(url: RelayUrl) -> RelayLabel:
    return RelayLabel(url)


def _derive_sample_hex(seed: str) -> str:
    return hashlib.sha256(seed.encode()).hexdigest()


def _derive_sample_pubkey(seed: str) -> str:
    return ns.Keys(ns.SecretKey.parse(_derive_sample_hex(seed))).public_key().to_hex()


def _log_sample_lines(log_panel: LogPanel | None) -> None:
    if log_panel is None:
        return
    logger = logging.getLogger(_SAMPLE_LOGGER)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    log_panel.attach(logger)
    logger.info("author fetch finished: 12 relays, 48 events")
    logger.warning("wss://broken.example.invalid: connection refused")
    logger.error("wss://paid.example.invalid: payment required")
    log_panel.detach(logger)


def _stitch_preview_images(output: Path, inputs: list[Path]) -> int:
    images = [QImage(str(path)) for path in inputs]
    stitched = QImage(sum(image.width() for image in images), max(image.height() for image in images), QImage.Format.Format_ARGB32)
    stitched.fill(Qt.GlobalColor.transparent)
    painter = QPainter(stitched)
    left = 0
    for image in images:
        painter.drawImage(left, 0, image)
        left += image.width()
    painter.end()
    return 0 if stitched.save(str(output)) else 1


if __name__ == "__main__":
    sys.exit(main())
