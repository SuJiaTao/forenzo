from functools import partial

from PySide6.QtWidgets import QWidget

from forenzo.core.events.format import format_npub, format_short_npub
from forenzo.core.identicon.truchet import TRUCHET_IDENTICON_STYLE
from forenzo.core.users.model import UnresolvedAuthor
from forenzo.gui.identicon.label import build_identicon_label, pick_identicon_banner_color
from forenzo.gui.users.constants import UNRESOLVED_LABEL
from forenzo.gui.widgets.card import Card
from forenzo.gui.widgets.title_block import TitleBlock


class UnresolvedCard(Card):
    def __init__(self, author: UnresolvedAuthor) -> None:
        title = TitleBlock()
        title.show_title_text(format_short_npub(author.pubkey), UNRESOLVED_LABEL)
        title.setToolTip(format_npub(author.pubkey))
        seed = bytes.fromhex(author.pubkey)
        build_avatar = partial(build_identicon_label, TRUCHET_IDENTICON_STYLE, seed)
        super().__init__(build_avatar, title, QWidget(), QWidget(), banner_color=pick_identicon_banner_color(seed))
