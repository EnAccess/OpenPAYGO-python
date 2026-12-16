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
        payload,
        last_count,
        extended_token,
        *,
        max_token_jump,
        max_token_jump_counter_sync,
    ):
        """The highest count to try."""
        if not extended_token and payload == OpenPAYGOTokenSemantics.COUNTER_SYNC_VALUE:
            return last_count + max_token_jump_counter_sync
        return last_count + max_token_jump

    @classmethod
    def mark_all_as_used(cls, highest_count, *, max_unused_older_tokens):
        """The used counts when all tokens up to `highest_count` count as used. Leaves
        out counts that are too old to be entered anyway."""
        oldest_count = max(0, highest_count - max_unused_older_tokens)
        return list(range(oldest_count, highest_count + 1))

    @classmethod
    def count_is_valid(
        cls,
        count,
        last_count,
        payload,
        token_type,
        used_counts,
        *,
        max_token_jump,
        max_unused_older_tokens,
    ):
        """Whether a token at `count` is accepted:

        - Counter sync tokens are accepted if they are less than `max_token_jump` behind
          `last_count`.
        - Newer tokens (`count` > `last_count`) are always accepted.
        - For all other tokens, `older_token_is_valid` decides.

        This does not check how far ahead a token is, see `get_max_count` for that.

        Note that a counter sync token is accepted even when its count is *below*
        last_count, which lets an operator rewind the counter to resynchronise a
        device. As a consequence, replaying an old counter sync token re-admits the
        Add Time tokens issued after it. Counter sync tokens are therefore an
        operator capability and must be treated as sensitive."""
        if payload == OpenPAYGOTokenSemantics.COUNTER_SYNC_VALUE:
            return count > last_count - max_token_jump
        if count > last_count:
            return True

        return cls.older_token_is_valid(
            count,
            last_count,
            token_type,
            used_counts,
            max_unused_older_tokens=max_unused_older_tokens,
        )

    @classmethod
    def older_token_is_valid(
        cls, count, last_count, token_type, used_counts, *, max_unused_older_tokens
    ):
        """Whether a token at or below `last_count` is accepted. Only unused ADD_TIME
        tokens less than `max_unused_older_tokens` behind are, so 0 refuses all of
        them."""
        older_tokens_allowed = max_unused_older_tokens > 0

        if not older_tokens_allowed or token_type != TokenType.ADD_TIME:
            return False

        is_recent = count > last_count - max_unused_older_tokens
        return is_recent and count not in used_counts

    @classmethod
    def update_used_counts(
        cls,
        past_used_counts,
        payload,
        new_count,
        token_type,
        *,
        max_unused_older_tokens,
    ):
        """The used counts after accepting a token at `new_count`:

        - An ADD_TIME token only marks its own count as used. Older ADD_TIME tokens can
          still be entered.
        - Any other token (SET_TIME, DISABLE_PAYG or COUNTER_SYNC) also marks all counts
          before it as used. Older ADD_TIME tokens can no longer be entered, as they
          would add time on top of what was just set.

        Counts that are too old to be entered anyway are dropped. Returns None if
        `past_used_counts` is None or empty."""
        if not past_used_counts:
            # Nothing is tracked yet: `decode_token` is what starts the tracking
            return None

        highest_count = max(new_count, *past_used_counts)
        all_counts = cls.mark_all_as_used(
            highest_count, max_unused_older_tokens=max_unused_older_tokens
        )
        only_marks_itself = (
            token_type == TokenType.ADD_TIME
            and payload != OpenPAYGOTokenSemantics.COUNTER_SYNC_VALUE
            and payload != OpenPAYGOTokenSemantics.PAYG_DISABLE_VALUE
        )
        if only_marks_itself:
            return [c for c in all_counts if c == new_count or c in past_used_counts]
        return all_counts
