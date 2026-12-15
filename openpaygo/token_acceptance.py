from .token_semantics import OpenPAYGOTokenSemantics, TokenType


class OpenPAYGOTokenAcceptance(object):
    """Whether a device accepts a token at a count, given the tokens it has already
    used. Only devices need this: the server always issues the next count.

    The limits are passed in by the caller, so a device can choose its own (the
    defaults are on `OpenPAYGOTokenDecoder`):

    - `max_token_jump`: how far ahead of the last count a token may be.
    - `max_token_jump_counter_sync`: the same, for a standard counter sync token.
    - `max_unused_older_tokens`: how far behind the last count an unused ADD_TIME
      token may still be entered.
    """

    @classmethod
    def get_max_count(
        cls,
        raw_value,
        last_count,
        extended_token,
        *,
        max_token_jump,
        max_token_jump_counter_sync,
    ):
        """The highest count to try."""
        if (
            not extended_token
            and raw_value == OpenPAYGOTokenSemantics.COUNTER_SYNC_VALUE
        ):
            return last_count + max_token_jump_counter_sync
        return last_count + max_token_jump

    @classmethod
    def count_is_valid(
        cls,
        count,
        last_count,
        raw_value,
        token_type,
        used_counts,
        *,
        max_token_jump,
        max_unused_older_tokens,
    ):
        """Whether a token at `count` is accepted after `last_count`. Newer tokens
        are, and so are unused older ADD_TIME tokens within `max_unused_older_tokens`.
        Counter sync tokens are accepted within `max_token_jump` of the last count.

        Note that a counter sync token is accepted even when its count is *below*
        last_count, which lets an operator rewind the counter to resynchronise a
        device. As a consequence, replaying an old counter sync token re-admits the
        Add Time tokens issued after it. Counter sync tokens are therefore an
        operator capability and must be treated as sensitive."""
        if raw_value == OpenPAYGOTokenSemantics.COUNTER_SYNC_VALUE:
            if count > (last_count - max_token_jump):
                return True
        elif count > last_count:
            return True
        elif max_unused_older_tokens > 0:
            if count > last_count - max_unused_older_tokens:
                if count not in used_counts and token_type == TokenType.ADD_TIME:
                    return True
        return False

    @classmethod
    def update_used_counts(
        cls,
        past_used_counts,
        raw_value,
        new_count,
        token_type,
        *,
        max_unused_older_tokens,
    ):
        """The used counts after accepting a token at `new_count`."""
        if not past_used_counts:
            return None
        highest_count = max(past_used_counts) if past_used_counts else 0
        if new_count > highest_count:
            highest_count = new_count
        bottom_range = highest_count - max_unused_older_tokens
        used_counts = []
        if (
            token_type != TokenType.ADD_TIME
            or raw_value == OpenPAYGOTokenSemantics.COUNTER_SYNC_VALUE
            or raw_value == OpenPAYGOTokenSemantics.PAYG_DISABLE_VALUE
        ):
            # If it is not an Add-Time token, we mark all the past tokens as used in the
            # range
            for count in range(bottom_range, highest_count + 1):
                used_counts.append(count)
        else:
            # If it is an Add-Time token, we just mark the tokens actually used in the
            # range
            for count in range(bottom_range, highest_count + 1):
                if count == new_count or count in past_used_counts:
                    used_counts.append(count)
        return used_counts
