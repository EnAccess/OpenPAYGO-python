from typing_extensions import deprecated

from .token_hashing import OpenPAYGOTokenHashing
from .token_semantics import OpenPAYGOTokenSemantics, TokenType


class OpenPAYGOTokenEncoder(object):
    """Generates OpenPAYGO Tokens using the following chain:

    - `OpenPAYGOTokenSemantics` derives the payload and count for a given token type and
      value (requires knowledge of the current counts)
    - `OpenPAYGOTokenHashing` turns payload and count into a token."""

    @classmethod
    def generate_token(
        cls,
        secret_key,
        count,
        value=None,
        token_type=TokenType.ADD_TIME,
        starting_code=None,
        value_divider=1,
        restricted_digit_set=False,
        extended_token=False,
    ):
        secret_key = OpenPAYGOTokenHashing.load_secret_key_from_hex(secret_key)
        if not starting_code:
            # We generate the starting code from the key if not provided
            starting_code = OpenPAYGOTokenHashing.generate_starting_code(secret_key)
        payload, new_count = OpenPAYGOTokenSemantics.get_payload_and_count(
            token_type, value, count, value_divider, extended_token
        )
        token = OpenPAYGOTokenHashing.encode(
            starting_code,
            secret_key,
            payload,
            new_count,
            restricted_digit_set,
            extended_token,
        )
        return new_count, token

    # Deprecated, kept for existing callers: generate_token for a payload that is
    # already known, with the key as bytes

    @classmethod
    @deprecated("Use OpenPAYGOTokenEncoder.generate_token.")
    def generate_standard_token(
        cls,
        starting_code=None,
        key=None,
        value=None,
        count=None,
        mode=TokenType.ADD_TIME,
        restricted_digit_set=False,
    ):
        new_count = OpenPAYGOTokenSemantics.get_new_count(count, mode)
        final_token = OpenPAYGOTokenHashing.encode(
            starting_code, key, value, new_count, restricted_digit_set
        )
        return new_count, final_token

    @classmethod
    @deprecated("Use OpenPAYGOTokenEncoder.generate_token with extended_token=True.")
    def generate_extended_token(
        cls,
        starting_code,
        key,
        value,
        count,
        mode=TokenType.ADD_TIME,
        restricted_digit_set=False,
    ):
        new_count = OpenPAYGOTokenSemantics.get_new_count(count, mode)
        final_token = OpenPAYGOTokenHashing.encode(
            starting_code,
            key,
            value,
            new_count,
            restricted_digit_set,
            extended_token=True,
        )
        return new_count, final_token
