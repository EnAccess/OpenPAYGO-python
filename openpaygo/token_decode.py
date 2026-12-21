from typing_extensions import deprecated

from .token_acceptance import OpenPAYGOTokenAcceptance
from .token_hashing import OpenPAYGOTokenHashing
from .token_semantics import OpenPAYGOTokenSemantics, TokenType


class OpenPAYGOTokenDecoder(object):
    """Decodes OpenPAYGO Tokens using the following chain:

    - `OpenPAYGOTokenHashing` finds the payload and count from a given token
    - `OpenPAYGOTokenSemantics` gives their token type and value
    - `OpenPAYGOTokenAcceptance` decides whether the device accepts the token

    The acceptance limits are set here, so a device can change them on this class
    or a subclass."""

    MAX_TOKEN_JUMP = 64
    MAX_TOKEN_JUMP_COUNTER_SYNC = 100
    # How far behind the last count an unused ADD_TIME token may still be entered.
    # Older tokens are allowed by default, set this to 0 to refuse them all
    MAX_UNUSED_OLDER_TOKENS = 8 * 2

    @classmethod
    def decode_token(
        cls,
        token,
        secret_key,
        count,
        used_counts=None,
        starting_code=None,
        value_divider=1,
        restricted_digit_set=False,
    ):
        secret_key = OpenPAYGOTokenHashing.load_secret_key_from_hex(secret_key)
        if not starting_code:
            # We generate the starting code from the key if not provided
            starting_code = OpenPAYGOTokenHashing.generate_starting_code(secret_key)
        return cls._decode(
            token,
            starting_code,
            secret_key,
            count,
            used_counts,
            restricted_digit_set,
            value_divider=value_divider,
        )

    @classmethod
    def _decode(
        cls,
        token,
        starting_code,
        key,
        last_count,
        used_counts,
        restricted_digit_set,
        extended_token=None,
        value_divider=None,
    ):
        """`decode_token` with the key as bytes. `extended_token` is detected from the
        token if None. The value is not divided if `value_divider` is None."""
        # How far ahead a token may be depends on its type, which is only known once
        # decoded: we search up to the highest limit, and apply the actual one below
        highest_jump = max(cls.MAX_TOKEN_JUMP, cls.MAX_TOKEN_JUMP_COUNTER_SYNC)
        payload, matching_counts, extended_token = OpenPAYGOTokenHashing.decode(
            starting_code,
            key,
            token,
            last_count + highest_jump,
            restricted_digit_set,
            extended_token,
        )
        if not used_counts:
            # None or empty: the tracking starts here. Which of the tokens so far were
            # used is unknown, and accepting one again would credit it twice
            used_counts = OpenPAYGOTokenAcceptance.mark_all_as_used(
                last_count, max_unused_older_tokens=cls.MAX_UNUSED_OLDER_TOKENS
            )
        valid_older_token = False
        # Every count at which the token matches, from the oldest: an older match
        # can be an accidental collision at a used count, so later ones are tried
        for token_count in matching_counts:
            token_type, value = OpenPAYGOTokenSemantics.get_token_type_and_value(
                payload, token_count, extended_token, value_divider
            )
            max_count = OpenPAYGOTokenAcceptance.get_max_count(
                token_type,
                last_count,
                max_token_jump=cls.MAX_TOKEN_JUMP,
                max_token_jump_counter_sync=cls.MAX_TOKEN_JUMP_COUNTER_SYNC,
            )
            if token_count > max_count:
                # Too far ahead for its type. A later match can be at a count of the
                # other parity, so of another type with a higher limit
                continue
            if OpenPAYGOTokenAcceptance.count_is_valid(
                token_count,
                last_count,
                token_type,
                used_counts,
                max_token_jump=cls.MAX_TOKEN_JUMP,
                max_unused_older_tokens=cls.MAX_UNUSED_OLDER_TOKENS,
            ):
                updated_counts = OpenPAYGOTokenAcceptance.update_used_counts(
                    used_counts,
                    token_count,
                    token_type,
                    max_unused_older_tokens=cls.MAX_UNUSED_OLDER_TOKENS,
                )
                return value, token_type, token_count, updated_counts
            valid_older_token = True
        if valid_older_token:
            return None, TokenType.ALREADY_USED, None, None
        return None, TokenType.INVALID, None, None

    # Deprecated, kept for existing callers

    @classmethod
    @deprecated(
        "Use decode_token, which returns the updated used counts, or "
        "OpenPAYGOTokenAcceptance.update_used_counts."
    )
    def update_used_counts(cls, past_used_counts, value, new_count, type):
        # `value` is ignored: the rules depend on the token type
        return OpenPAYGOTokenAcceptance.update_used_counts(
            past_used_counts,
            new_count,
            type,
            max_unused_older_tokens=cls.MAX_UNUSED_OLDER_TOKENS,
        )

    # decode_token for a standard or extended token, with the key as bytes

    @classmethod
    @deprecated("Use OpenPAYGOTokenDecoder.decode_token.")
    def get_activation_value_count_and_type_from_token(
        cls,
        token,
        starting_code,
        key,
        last_count,
        restricted_digit_set=False,
        used_counts=None,
    ):
        return cls._decode(
            token,
            starting_code,
            key,
            last_count,
            used_counts,
            restricted_digit_set,
            extended_token=False,
        )

    @classmethod
    @deprecated("Use OpenPAYGOTokenDecoder.decode_token.")
    def get_activation_value_count_from_extended_token(
        cls,
        token,
        starting_code,
        key,
        last_count,
        restricted_digit_set=False,
        used_counts=None,
    ):
        return cls._decode(
            token,
            starting_code,
            key,
            last_count,
            used_counts,
            restricted_digit_set,
            extended_token=True,
        )
