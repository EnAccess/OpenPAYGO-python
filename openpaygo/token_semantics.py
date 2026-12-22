from enum import IntEnum


class TokenType(IntEnum):
    ADD_TIME = 1
    SET_TIME = 2
    DISABLE_PAYG = 3
    COUNTER_SYNC = 4
    # Decoding results from the acceptance rules, not types a token can have
    INVALID = 10
    ALREADY_USED = 11


class OpenPAYGOTokenSemantics(object):
    """Payload + count <-> token type + value.

    - A payload up to MAX_ACTIVATION_VALUE is a number of time units (days,
      divided by the device's value divider).
    - On standard tokens, the payloads PAYG_DISABLE_VALUE (998) and
      COUNTER_SYNC_VALUE (999) are reserved for DISABLE_PAYG and COUNTER_SYNC, which
      have no value.
    - Odd counts are for SET_TIME, DISABLE_PAYG and COUNTER_SYNC, even counts for
      ADD_TIME. The token itself has no type field: the count's parity carries it.

    The two directions do not need the same information:

    - Decoding (`get_token_type_and_value`): payload + count -> token type + value.
      The token's own count is enough.
    - Encoding (`get_payload_and_count`): token type + value + last count -> payload +
      new count. The token has no count yet. It has to be higher than the count of the
      last token and have the right parity for the token type, so the last count is
      needed too.
    """

    MAX_ACTIVATION_VALUE = 995
    MAX_ACTIVATION_VALUE_EXTENDED = 999999
    PAYG_DISABLE_VALUE = 998
    COUNTER_SYNC_VALUE = 999

    @classmethod
    def get_payload_and_count(
        cls, token_type, value=None, last_count=0, value_divider=1, extended_token=False
    ):
        """The payload and new count that represent a token type and value.

        `last_count` is the count of the last token, not of this one: the new count is
        derived from it (see `get_new_count`). The value is multiplied by
        `value_divider` and rounded to give the payload.

        Apart from needing `last_count`, this is the reverse of
        `get_token_type_and_value`, given the same `value_divider` and
        `extended_token`."""
        payload = cls._get_payload(token_type, value, value_divider, extended_token)
        new_count = cls.get_new_count(last_count, token_type)
        return payload, new_count

    @classmethod
    def get_token_type_and_value(
        cls, payload, count, extended_token=False, value_divider=None
    ):
        """The token type and value that a payload stands for.

        `count` is the count of the token itself. The payload is divided by
        `value_divider` to give the value, or returned as is if that is None. The value
        is None for DISABLE_PAYG and COUNTER_SYNC, as their payload only encodes the
        token type.

        This is the reverse of `get_payload_and_count`, given the same `value_divider`
        and `extended_token`: it returns the token type and value that were passed
        there, up to the rounding of the payload."""
        value = payload / value_divider if payload and value_divider else payload
        if count % 2:
            if not extended_token:
                if payload == cls.COUNTER_SYNC_VALUE:
                    return TokenType.COUNTER_SYNC, None
                if payload == cls.PAYG_DISABLE_VALUE:
                    return TokenType.DISABLE_PAYG, None
            return TokenType.SET_TIME, value
        return TokenType.ADD_TIME, value

    @classmethod
    def get_new_count(cls, last_count, token_type):
        """The count of the next token of type `token_type`: the first count after
        `last_count`, the count of the last token, with the right parity."""
        last_count_odd = last_count % 2
        if token_type in [
            TokenType.SET_TIME,
            TokenType.DISABLE_PAYG,
            TokenType.COUNTER_SYNC,
        ]:
            if last_count_odd:
                return last_count + 2
            return last_count + 1
        if last_count_odd:
            return last_count + 1
        return last_count + 2

    @classmethod
    def _get_payload(
        cls, token_type, value=None, value_divider=1, extended_token=False
    ):
        """The payload that represents a token type and value (multiplied by
        `value_divider`)."""
        if token_type in [TokenType.ADD_TIME, TokenType.SET_TIME]:
            if value is None:
                raise ValueError(
                    f"Value required for token type {TokenType(token_type).name}."
                )
            payload = int(round(value * value_divider, 0))
            if extended_token:
                max_value = cls.MAX_ACTIVATION_VALUE_EXTENDED
            else:
                max_value = cls.MAX_ACTIVATION_VALUE
            if payload > max_value:
                raise ValueError("The value provided is too high.")
            return payload
        elif value:
            raise ValueError("A value is not allowed for this token type.")
        elif token_type == TokenType.DISABLE_PAYG:
            return cls.PAYG_DISABLE_VALUE
        elif token_type == TokenType.COUNTER_SYNC:
            return cls.COUNTER_SYNC_VALUE
        else:
            raise ValueError("The token type provided is not supported.")
