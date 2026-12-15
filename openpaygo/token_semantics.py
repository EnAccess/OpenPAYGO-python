class TokenType(object):
    ADD_TIME = 1
    SET_TIME = 2
    DISABLE_PAYG = 3
    COUNTER_SYNC = 4
    # Decoding results from the acceptance rules, not types a token can have
    INVALID = 10
    ALREADY_USED = 11


class OpenPAYGOTokenSemantics(object):
    """Raw value + count <-> token type + value.

    - A raw value up to MAX_ACTIVATION_VALUE is a number of time units (days,
      divided by the device's value divider).
    - On standard tokens, the raw values PAYG_DISABLE_VALUE (998) and
      COUNTER_SYNC_VALUE (999) are reserved for DISABLE_PAYG and COUNTER_SYNC, which
      have no value.
    - Odd counts are for SET_TIME, DISABLE_PAYG and COUNTER_SYNC, even counts for
      ADD_TIME. The token itself has no type field: the count's parity carries it.
    """

    MAX_ACTIVATION_VALUE = 995
    MAX_ACTIVATION_VALUE_EXTENDED = 999999
    PAYG_DISABLE_VALUE = 998
    COUNTER_SYNC_VALUE = 999

    @classmethod
    def get_raw_value_and_count(
        cls, token_type, value=None, count=0, value_divider=1, extended_token=False
    ):
        """The raw value and count that represent a token type and value, for the
        next token after a token with count `count`. The reverse of
        `get_token_type_and_value`."""
        raw_value = cls._get_raw_value(token_type, value, value_divider, extended_token)
        new_count = cls.get_new_count(count, token_type)
        return raw_value, new_count

    @classmethod
    def get_token_type_and_value(cls, raw_value, count, extended_token=False):
        """The token type and value that a raw value at a given count stands for.
        The value is None for DISABLE_PAYG and COUNTER_SYNC."""
        if count % 2:
            if not extended_token:
                if raw_value == cls.COUNTER_SYNC_VALUE:
                    return TokenType.COUNTER_SYNC, None
                if raw_value == cls.PAYG_DISABLE_VALUE:
                    return TokenType.DISABLE_PAYG, None
            return TokenType.SET_TIME, raw_value
        return TokenType.ADD_TIME, raw_value

    @classmethod
    def get_new_count(cls, count, token_type):
        """The count of the next token of type `token_type`, after a token with
        count `count`."""
        current_count_odd = count % 2
        if token_type in [
            TokenType.SET_TIME,
            TokenType.DISABLE_PAYG,
            TokenType.COUNTER_SYNC,
        ]:
            if current_count_odd:
                return count + 2
            return count + 1
        if current_count_odd:
            return count + 1
        return count + 2

    @classmethod
    def _get_raw_value(
        cls, token_type, value=None, value_divider=1, extended_token=False
    ):
        """The raw value that represents a token type and value (multiplied by
        `value_divider`)."""
        if token_type in [TokenType.ADD_TIME, TokenType.SET_TIME]:
            raw_value = int(round(value * value_divider, 0))
            if extended_token:
                max_value = cls.MAX_ACTIVATION_VALUE_EXTENDED
            else:
                max_value = cls.MAX_ACTIVATION_VALUE
            if raw_value > max_value:
                raise ValueError("The value provided is too high.")
            return raw_value
        elif value:
            raise ValueError("A value is not allowed for this token type.")
        elif token_type == TokenType.DISABLE_PAYG:
            return cls.PAYG_DISABLE_VALUE
        elif token_type == TokenType.COUNTER_SYNC:
            return cls.COUNTER_SYNC_VALUE
        else:
            raise ValueError("The token type provided is not supported.")
