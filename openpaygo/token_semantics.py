class TokenType(object):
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
    """

    MAX_ACTIVATION_VALUE = 995
    MAX_ACTIVATION_VALUE_EXTENDED = 999999
    PAYG_DISABLE_VALUE = 998
    COUNTER_SYNC_VALUE = 999

    @classmethod
    def get_payload_and_count(
        cls, token_type, value=None, count=0, value_divider=1, extended_token=False
    ):
        """The payload and count that represent a token type and value, for the
        next token after a token with count `count`. The reverse of
        `get_token_type_and_value`."""
        payload = cls._get_payload(token_type, value, value_divider, extended_token)
        new_count = cls.get_new_count(count, token_type)
        return payload, new_count

    @classmethod
    def get_token_type_and_value(cls, payload, count, extended_token=False):
        """The token type and value that a payload at a given count stands for.
        The value is None for DISABLE_PAYG and COUNTER_SYNC."""
        if count % 2:
            if not extended_token:
                if payload == cls.COUNTER_SYNC_VALUE:
                    return TokenType.COUNTER_SYNC, None
                if payload == cls.PAYG_DISABLE_VALUE:
                    return TokenType.DISABLE_PAYG, None
            return TokenType.SET_TIME, payload
        return TokenType.ADD_TIME, payload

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
    def _get_payload(
        cls, token_type, value=None, value_divider=1, extended_token=False
    ):
        """The payload that represents a token type and value (multiplied by
        `value_divider`)."""
        if token_type in [TokenType.ADD_TIME, TokenType.SET_TIME]:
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
