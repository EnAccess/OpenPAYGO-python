import codecs
import struct

import siphash


class _OpenPAYGOTokenFormat(object):
    """What standard and extended tokens have in common: the value digits at the
    end of the token, and the restricted digit set (digits 1 to 4, 2 bits each)."""

    TOKEN_VALUE_OFFSET = None  # 10 ** (number of value digits)
    MAX_BASE = None  # TOKEN_VALUE_OFFSET - 1
    BITS = None  # bits of a token, for the restricted digit set
    DIGITS = None  # digits of a token
    RESTRICTED_DIGITS = None  # digits of a token in the restricted digit set

    @classmethod
    def get_token_base(cls, code):
        """The value digits (last digits) of a code."""
        return int(code) % cls.TOKEN_VALUE_OFFSET

    @classmethod
    def put_base_in_token(cls, token, token_base):
        """`token` with its value digits replaced by `token_base`."""
        return token - cls.get_token_base(token) + token_base

    @classmethod
    def generate_hash(cls, key, value):
        return siphash.SipHash_2_4(key, value).hash()

    @classmethod
    def convert_to_4_digit_token(cls, source):
        restricted_digit_token = ""
        bit_array = cls._bit_array_from_int(source, cls.BITS)
        for i in range(cls.RESTRICTED_DIGITS):
            this_array = bit_array[i * 2 : (i * 2) + 2]
            restricted_digit_token += str(cls._bit_array_to_int(this_array) + 1)
        return int(restricted_digit_token)

    @classmethod
    def convert_from_4_digit_token(cls, source):
        bit_array = []
        for digit in str(source):
            digit = int(digit) - 1
            this_array = cls._bit_array_from_int(digit, 2)
            bit_array += this_array
        return cls._bit_array_to_int(bit_array)

    @classmethod
    def _bit_array_to_int(cls, bit_array):
        integer = 0
        for bit in bit_array:
            integer = (integer << 1) | bit
        return integer

    @classmethod
    def _bit_array_from_int(cls, source, bits):
        bit_array = []
        for i in range(bits):
            bit_array += [bool(source & (1 << (bits - 1 - i)))]
        return bit_array


class OpenPAYGOTokenHashingStandard(_OpenPAYGOTokenFormat):
    """Standard tokens: 9 digits (29.5 bits), the last 3 carry the value."""

    TOKEN_VALUE_OFFSET = 1000
    MAX_BASE = 999
    BITS = 30
    DIGITS = 9
    RESTRICTED_DIGITS = 15

    @classmethod
    def generate_next_token(cls, last_code, key):
        """One step of the hash chain."""
        conformed_token = struct.pack(">L", last_code)  # We convert the token to bytes
        conformed_token += conformed_token  # We duplicate it to fit the minimum length
        token_hash = cls.generate_hash(key, conformed_token)  # We hash it
        return cls.convert_hash_to_token(token_hash)  # We convert to token and return

    @classmethod
    def convert_hash_to_token(cls, this_hash):
        hash_int = struct.pack(">Q", this_hash)  # We convert the hash to bytes
        hi_hash = struct.unpack(">L", hash_int[0:4])[0]  # We split it in two 32bits INT
        lo_hash = struct.unpack(">L", hash_int[4:8])[0]
        result_hash = (
            hi_hash ^ lo_hash
        )  # We XOR the two together to get a single 32bits INT
        # We convert the 32bits value to an INT no greater than 9 digits
        return cls._convert_to_29_5_bits(result_hash)

    @classmethod
    def _convert_to_29_5_bits(cls, source):
        mask = ((1 << (32 - 2 + 1)) - 1) << 2
        temp = (source & mask) >> 2
        if temp > 999999999:
            temp = temp - 73741825
        return temp


class OpenPAYGOTokenHashingExtended(_OpenPAYGOTokenFormat):
    """Extended tokens: 12 digits (39.5 bits), the last 6 carry the value."""

    TOKEN_VALUE_OFFSET = 1000000
    MAX_BASE = 999999
    BITS = 40
    DIGITS = 12
    RESTRICTED_DIGITS = 20

    @classmethod
    def generate_next_token(cls, last_code, key):
        """One step of the hash chain."""
        conformed_token = struct.pack(">Q", last_code)  # We convert the token to bytes
        token_hash = cls.generate_hash(key, conformed_token)  # We hash it
        return cls.convert_hash_to_token(token_hash)  # We convert to token and return

    @classmethod
    def convert_hash_to_token(cls, this_hash):
        # We convert the 64bits value to an INT no greater than 12 digits
        return cls._convert_to_40_bits(this_hash)

    @classmethod
    def _convert_to_40_bits(cls, source):
        mask = ((1 << (64 - 24 + 1)) - 1) << 24
        temp = (source & mask) >> 24
        if temp > 999999999999:
            temp = temp - 99511627777
        return temp


class OpenPAYGOTokenHashing(object):
    """Raw value + count <-> token code.

    A token is the code at position `count` of a keyed hash chain (SipHash-2-4 with
    the device's secret key) that starts at the device's starting code, with the
    raw value in its last digits (3 for standard tokens, 6 for extended ones). The
    count is not stored in the token: decoding finds it by walking the chain until
    the token matches.

    This is a keyed hash, not encryption: nothing is ever decrypted, and the raw
    value is readable from the last digits. The other digits authenticate the token.
    """

    @classmethod
    def encode(
        cls,
        starting_code,
        key,
        raw_value,
        count,
        restricted_digit_set=False,
        extended_token=False,
    ):
        """The token code at position `count` of the hash chain, carrying
        `raw_value`.

        `key` is the secret key as bytes. Returns the token as a string.
        """
        token_format = cls.get_format(extended_token)
        if not 0 <= raw_value <= token_format.MAX_BASE:
            raise ValueError("The raw value does not fit in the token.")
        if count < 0:
            raise ValueError("The count cannot be negative.")

        # We put the value in the last digits of the starting code
        token_base = cls._encode_base(
            token_format.get_token_base(starting_code), raw_value, extended_token
        )
        current_token = token_format.put_base_in_token(starting_code, token_base)
        for _ in range(count):
            current_token = token_format.generate_next_token(current_token, key)
        # And put the value back in the last digits
        token = token_format.put_base_in_token(current_token, token_base)
        return cls.format_token(token, restricted_digit_set, extended_token)

    @classmethod
    def get_raw_value(cls, token, starting_code, extended_token=False):
        """The raw value carried in the last digits of a token value (see
        `parse_token`). This needs no key."""
        token_format = cls.get_format(extended_token)
        return cls._decode_base(
            token_format.get_token_base(starting_code),
            token_format.get_token_base(token),
            extended_token,
        )

    @classmethod
    def get_matching_counts(
        cls, token, starting_code, key, max_count, extended_token=False
    ):
        """Yields, in increasing order, every count from 0 to `max_count` at which
        the hash chain gives the token value `token` (see `parse_token`)."""
        token_format = cls.get_format(extended_token)
        token_base = token_format.get_token_base(token)
        current_code = token_format.put_base_in_token(starting_code, token_base)
        for count in range(max_count + 1):
            if token_format.put_base_in_token(current_code, token_base) == token:
                yield count
            current_code = token_format.generate_next_token(current_code, key)

    # Keys and starting codes

    @classmethod
    def load_secret_key_from_hex(cls, secret_key):
        """The secret key as bytes, from its 32 character hexadecimal form."""
        try:
            return codecs.decode(secret_key, "hex")
        except Exception:
            raise ValueError(
                "The secret key provided is not correctly formatted, it should be 32 "
                "hexadecimal characters. "
            )

    @classmethod
    def generate_starting_code(cls, key):
        """The default starting code of a device: a hash of its key (as bytes)."""
        standard = OpenPAYGOTokenHashingStandard
        return standard.convert_hash_to_token(standard.generate_hash(key, key))

    # Token formats

    @classmethod
    def get_format(cls, extended_token=False):
        """The class with the hash chain step and digit handling for the token
        format."""
        if extended_token:
            return OpenPAYGOTokenHashingExtended
        return OpenPAYGOTokenHashingStandard

    @classmethod
    def parse_token(cls, token, restricted_digit_set=False, extended_token=None):
        """The token value of a token code as typed, and whether it is extended.

        The token value is the number the hash chain produced: for the restricted
        digit set, the digits 1 to 4 are only a spelling of it (2 bits each) and are
        converted back. If `extended_token` is None, it is detected from the length
        of `token`, which must then be a string so leading zeros count.
        """
        if extended_token is None:
            extended_token = cls._is_extended_token(token, restricted_digit_set)
        token_value = int(token)
        if restricted_digit_set:
            token_format = cls.get_format(extended_token)
            token_value = token_format.convert_from_4_digit_token(token_value)
        return token_value, extended_token

    @classmethod
    def format_token(
        cls, token_value, restricted_digit_set=False, extended_token=False
    ):
        """The token code to type for a token value. The reverse of `parse_token`."""
        token_format = cls.get_format(extended_token)
        if restricted_digit_set:
            token_value = token_format.convert_to_4_digit_token(token_value)
            return "{:0{}d}".format(token_value, token_format.RESTRICTED_DIGITS)
        return "{:0{}d}".format(token_value, token_format.DIGITS)

    @classmethod
    def _is_extended_token(cls, token, restricted_digit_set):
        standard = OpenPAYGOTokenHashingStandard
        extended = OpenPAYGOTokenHashingExtended
        if restricted_digit_set:
            max_standard = standard.RESTRICTED_DIGITS
            max_extended = extended.RESTRICTED_DIGITS
        else:
            max_standard, max_extended = standard.DIGITS, extended.DIGITS
        if len(token) <= max_standard:
            return False
        if len(token) <= max_extended:
            return True
        raise ValueError("Token is too long")

    # Value digits

    @classmethod
    def _encode_base(cls, starting_code_base, raw_value, extended_token):
        """The value digits of the token: the raw value added to the starting
        code's value digits, wrapping around."""
        offset = cls.get_format(extended_token).TOKEN_VALUE_OFFSET
        return (starting_code_base + raw_value) % offset

    @classmethod
    def _decode_base(cls, starting_code_base, token_base, extended_token):
        """The reverse of `_encode_base`."""
        offset = cls.get_format(extended_token).TOKEN_VALUE_OFFSET
        return (token_base - starting_code_base) % offset
