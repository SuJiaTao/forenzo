from forenzo.core.directory.model import RelayUrl
from forenzo.gui.directory.relay_list.constants import SCHEME_SEPARATOR


def format_relay_label(url: RelayUrl) -> str:
    return url.split(SCHEME_SEPARATOR, 1)[-1]
