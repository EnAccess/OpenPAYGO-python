"""Kept for compatibility: these names now live in `token_hashing` and
`token_semantics`. New code should use `OpenPAYGOTokenHashingExtended` and
`OpenPAYGOTokenSemantics` directly."""

from .token_hashing import OpenPAYGOTokenHashingExtended
from .token_semantics import OpenPAYGOTokenSemantics

__all__ = ["OpenPAYGOTokenSharedExtended"]


class OpenPAYGOTokenSharedExtended(OpenPAYGOTokenHashingExtended):
    """The extended token hashing primitives together with the semantic maximum
    value, as before the split into token_hashing and token_semantics."""

    MAX_ACTIVATION_VALUE = OpenPAYGOTokenSemantics.MAX_ACTIVATION_VALUE_EXTENDED
    TOKEN_VALUE_OFFSET_EXTENDED = OpenPAYGOTokenHashingExtended.TOKEN_VALUE_OFFSET
