from functools import partial

from PySide6.QtWidgets import QVBoxLayout, QWidget

from forenzo.core.content.format import format_event_json
from forenzo.core.directory.glyph import pick_relay_glyph
from forenzo.core.directory.model import RelayRecord
from forenzo.core.directory.summary import read_relay_summary
from forenzo.core.identicon.lattice import LATTICE_IDENTICON_STYLE
from forenzo.gui.directory.relay_list.format import format_relay_label
from forenzo.gui.identicon.label import build_identicon_label
from forenzo.gui.theme.constants import LAYOUT_GAP
from forenzo.gui.ui.card import Card
from forenzo.gui.ui.field_table import FieldTable
from forenzo.gui.ui.json_switch_view import JsonSwitchView
from forenzo.gui.ui.title_block import TitleBlock


class RelayCard(Card):
    def __init__(self, record: RelayRecord) -> None:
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
        build_icon = partial(build_identicon_label, LATTICE_IDENTICON_STYLE, record.url.encode(), glyph=pick_relay_glyph(summary.name, record.url))
        super().__init__(build_icon, title, body.json_toggle, body)
