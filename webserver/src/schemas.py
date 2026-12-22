from enum import Enum
from typing import Annotated

from openpaygo import TokenType
from pydantic import BaseModel, ConfigDict, Field, model_validator

# The time to generate or decode a token grows with the count, so it has to be limited
MAX_COUNT = 65535

Count = Annotated[int, Field(ge=0, le=MAX_COUNT)]


class TokenTypeName(str, Enum):
    """Token types that can be generated."""

    ADD_TIME = "ADD_TIME"
    SET_TIME = "SET_TIME"
    DISABLE_PAYG = "DISABLE_PAYG"
    COUNTER_SYNC = "COUNTER_SYNC"

    @property
    def library_value(self) -> int:
        return getattr(TokenType, self.value)

    @property
    def has_value(self) -> bool:
        return self in (TokenTypeName.ADD_TIME, TokenTypeName.SET_TIME)


class DecodedTokenTypeName(str, Enum):
    """Token types that decoding can result in."""

    ADD_TIME = "ADD_TIME"
    SET_TIME = "SET_TIME"
    DISABLE_PAYG = "DISABLE_PAYG"
    COUNTER_SYNC = "COUNTER_SYNC"
    ALREADY_USED = "ALREADY_USED"
    INVALID = "INVALID"

    @classmethod
    def from_library_value(cls, token_type: int) -> "DecodedTokenTypeName":
        return next(
            name for name in cls if getattr(TokenType, name.value) == token_type
        )


class DeviceParameters(BaseModel):
    """What both requests need to know about the device."""

    # A misspelt optional field would otherwise silently give a wrong token
    model_config = ConfigDict(extra="forbid")

    secret_key: str = Field(
        pattern=r"^[0-9a-fA-F]{32}$",
        description="Secret key of the device, as 32 hexadecimal characters.",
    )
    starting_code: int | None = Field(
        default=None,
        ge=1,
        le=999_999_999,
        description="Derived from the secret key if not provided.",
    )
    value_divider: int = Field(default=1, ge=1, le=1_000_000)
    restricted_digit_set: bool = Field(
        default=False, description="Whether tokens only use the digits 1 to 4."
    )


class GenerateTokenRequest(DeviceParameters):
    count: Count = Field(description="Count of the last token generated.")
    token_type: TokenTypeName = TokenTypeName.ADD_TIME
    value: float | None = Field(
        default=None,
        ge=0,
        le=999_999,
        description="Required for ADD_TIME and SET_TIME, not allowed otherwise. "
        "Multiplied by value_divider, it can be up to 995 (999999 if extended).",
    )
    extended_token: bool = False

    @model_validator(mode="after")
    def check_token_type(self) -> "GenerateTokenRequest":
        name = self.token_type.value
        if self.token_type.has_value:
            if self.value is None:
                raise ValueError(f"A value is required for {name}.")
        elif self.value is not None:
            raise ValueError(f"A value is not allowed for {name}.")
        elif self.extended_token:
            # It would be decoded as a SET_TIME token
            raise ValueError(f"Extended tokens do not support {name}.")
        return self


class GenerateTokenResponse(BaseModel):
    token: str
    updated_count: int = Field(description="To be saved as the device's new count.")


class DecodeTokenRequest(DeviceParameters):
    token: str = Field(pattern=r"^[0-9]+$", max_length=20)
    count: Count = Field(description="Highest token count used so far.")
    used_counts: list[Annotated[int, Field(ge=0)]] | None = Field(
        default=None,
        max_length=256,
        description="updated_used_counts from the last valid token.",
    )


class DecodeTokenResponse(BaseModel):
    token_type: DecodedTokenTypeName
    value: float | None
    updated_count: int | None
    updated_used_counts: list[int] | None
