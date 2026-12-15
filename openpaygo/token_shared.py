"""Kept for compatibility: these names now live in `token_hashing` and
`token_semantics`. New code should use `OpenPAYGOTokenHashing`,
`OpenPAYGOTokenHashingStandard` and `OpenPAYGOTokenSemantics` directly."""

from .token_hashing import OpenPAYGOTokenHashing, OpenPAYGOTokenHashingStandard
from .token_semantics import OpenPAYGOTokenSemantics, TokenType

__all__ = ["OpenPAYGOTokenShared", "TokenType"]


class OpenPAYGOTokenShared(OpenPAYGOTokenHashingStandard):
    """The standard token hashing primitives together with the semantic constants,
    as before the split into token_hashing and token_semantics."""

    MAX_ACTIVATION_VALUE = OpenPAYGOTokenSemantics.MAX_ACTIVATION_VALUE
    PAYG_DISABLE_VALUE = OpenPAYGOTokenSemantics.PAYG_DISABLE_VALUE
    COUNTER_SYNC_VALUE = OpenPAYGOTokenSemantics.COUNTER_SYNC_VALUE

    @classmethod
    def generate_starting_code(cls, key):
        return OpenPAYGOTokenHashing.generate_starting_code(key)

    @classmethod
    def load_secret_key_from_hex(cls, secret_key):
        return OpenPAYGOTokenHashing.load_secret_key_from_hex(secret_key)
