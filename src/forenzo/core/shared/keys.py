from typing import NewType

import nostr_sdk as ns

from forenzo.core.shared.constants import PUBKEY_HEX_PATTERN

PubkeyHex = NewType("PubkeyHex", str)


def read_pubkey_hex(key: ns.PublicKey) -> PubkeyHex:
    return PubkeyHex(key.to_hex())


def parse_pubkey_hex(text: str) -> PubkeyHex | None:
    return PubkeyHex(text) if PUBKEY_HEX_PATTERN.fullmatch(text) else None
