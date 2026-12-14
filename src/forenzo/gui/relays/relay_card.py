from functools import partial

from PySide6.QtWidgets import QVBoxLayout, QWidget

from forenzo.core.events.format import format_event_json
from forenzo.core.relays.glyph import pick_relay_glyph
from forenzo.core.relays.model import RelayRecord, RelayVerdict
from forenzo.core.relays.summary import read_relay_summary
from forenzo.gui.identicon.label import build_icon_label
from forenzo.gui.relays.relay_icon import render_relay_icon_image
from forenzo.gui.relays.relay_list.format import format_relay_label
from forenzo.gui.theme.constants import LAYOUT_GAP
from forenzo.gui.widgets.card import Card
from forenzo.gui.widgets.field_table import FieldTable
from forenzo.gui.widgets.json_switch_view import JsonSwitchView
from forenzo.gui.widgets.title_block import TitleBlock


class RelayCard(Card):
    def __init__(self, record: RelayRecord, verdict: RelayVerdict) -> None:
        summary = read_relay_summary(record)
        title = TitleBlock()
        title.show_title_text(summary.name or format_relay_label(record.url), record.url)
        fields = QWidget()
        fields_layout = QVBoxLayout(fields)
        fields_layout.setContentsMargins(0, 0, 0, 0)
        fields_layout.setSpacing(LAYOUT_GAP)
        for rows in (summary.check_rows, summary.info_rows, summary.nip_rows, summary.origin_rows):
            table = FieldTable()
            fields_layout.addWidget(table)
            table.show_field_rows(rows)
        body = JsonSwitchView(fields)
        body.show_json_text(format_event_json(record.info.raw_json) if record.info is not None else "")
        glyph = pick_relay_glyph(summary.name, record.url)
        render_icon = partial(render_relay_icon_image, verdict, record.url, glyph, processing=False)
        build_icon = partial(build_icon_label, render_image=render_icon)
        super().__init__(build_icon, title, body.json_toggle, body)
