from importlib.metadata import version

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from openpaygo import decode_token, generate_token

from schemas import (
    DecodedTokenTypeName,
    DecodeTokenRequest,
    DecodeTokenResponse,
    GenerateTokenRequest,
    GenerateTokenResponse,
)

app = FastAPI(
    title="OpenPAYGO webserver",
    description="Stateless HTTP API to generate and decode OpenPAYGO Tokens. "
    "Nothing is stored: the caller keeps the secret keys and counts.",
    version=version("openpaygo"),
)


@app.exception_handler(RequestValidationError)
async def validation_error(
    request: Request, error: RequestValidationError
) -> JSONResponse:
    """FastAPI's default response repeats the input, which can contain the secret
    key."""
    detail = [{key: e[key] for key in ("type", "loc", "msg")} for e in error.errors()]
    return JSONResponse({"detail": detail}, status_code=422)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


# Not async, so that FastAPI runs these CPU-bound functions in a thread


@app.post("/tokens/generate")
def generate(request: GenerateTokenRequest) -> GenerateTokenResponse:
    try:
        updated_count, token = generate_token(
            secret_key=request.secret_key,
            count=request.count,
            value=request.value,
            token_type=request.token_type.library_value,
            starting_code=request.starting_code,
            value_divider=request.value_divider,
            restricted_digit_set=request.restricted_digit_set,
            extended_token=request.extended_token,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return GenerateTokenResponse(token=token, updated_count=updated_count)


@app.post("/tokens/decode")
def decode(request: DecodeTokenRequest) -> DecodeTokenResponse:
    """A token that is invalid or already used is a normal result (status 200), see
    `token_type`."""
    try:
        value, token_type, updated_count, updated_used_counts = decode_token(
            token=request.token,
            secret_key=request.secret_key,
            count=request.count,
            used_counts=request.used_counts,
            starting_code=request.starting_code,
            value_divider=request.value_divider,
            restricted_digit_set=request.restricted_digit_set,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return DecodeTokenResponse(
        token_type=DecodedTokenTypeName.from_library_value(token_type),
        value=value,
        updated_count=updated_count,
        updated_used_counts=updated_used_counts,
    )
