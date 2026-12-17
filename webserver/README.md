<p align="center">
  <a href="https://github.com/EnAccess/OpenPAYGO-python">
    <img
      src="https://enaccess.org/wp-content/uploads/2024/02/OpenPAYGO-Graphics-GitHub-2240-×-800.svg"
      alt="OpenPAYGO"
      width="640"
    >
  </a>
</p>
<p align="center">
    <em>OpenPAYGO is an Open Source ecosystem to enable pay-as-you-go functionality in new devices and products.</em>
</p>
<p align="center">
  <img
    alt="Project Status"
    src="https://img.shields.io/badge/Project%20Status-beta-orange"
  >
  <img
    alt="GitHub Workflow Status"
    src="https://img.shields.io/github/actions/workflow/status/EnAccess/OpenPAYGO-python/.github/workflows/check.yaml"
  >
  <a href="https://github.com/EnAccess/OpenPAYGO-python/blob/main/LICENSE" target="_blank">
    <img
      alt="License"
      src="https://img.shields.io/github/license/EnAccess/openpaygo-python"
    >
  </a>
</p>

---

# OpenPAYGO webserver

A small HTTP API around the [OpenPAYGO Python library](https://github.com/EnAccess/OpenPAYGO-python), to generate and decode OpenPAYGO Tokens from any programming language.

It is stateless: nothing is stored, so each request has to include the secret key and count of the device, and the caller has to save the updated count from the response.

> [!WARNING]
> Requests contain secret keys and the webserver has no authentication or TLS. Only run it on a private network, or behind a reverse proxy that provides both.

## Running it

The image is published on Docker Hub as [`enaccess/openpaygo-webserver`](https://hub.docker.com/r/enaccess/openpaygo-webserver):

```sh
docker run --rm -p 127.0.0.1:8000:8000 enaccess/openpaygo-webserver
```

The API documentation is then available on:

- <http://localhost:8000/docs>: Swagger UI, to try out requests from the browser
- <http://localhost:8000/redoc>: ReDoc, for reading
- <http://localhost:8000/openapi.json>: the OpenAPI schema, e.g. to generate a client

Both pages are [provided by FastAPI](https://fastapi.tiangolo.com/reference/openapi/docs/) and load their JavaScript from a CDN, so the browser needs internet access.

## Endpoints

| Endpoint                | Purpose          |
| ----------------------- | ---------------- |
| `POST /tokens/generate` | Generate a token |
| `POST /tokens/decode`   | Decode a token   |
| `GET /health`           | Health check     |

The parameters are those of `generate_token()` and `decode_token()`, described in the [library's README](https://github.com/EnAccess/OpenPAYGO-python/blob/main/README.md#getting-started---openpaygo-token), with these differences:

- Token types are passed by name, e.g. `"ADD_TIME"`.
- `count` can be at most 65535, as the time to process a token grows with it.
- `DISABLE_PAYG` and `COUNTER_SYNC` cannot be combined with `extended_token`, as the resulting token would be decoded as `SET_TIME`.

Requests that are not valid get a `422` response. Decoding a token that is `INVALID` or `ALREADY_USED` is not an error: the response is a `200` with that `token_type`.

### Generating a token

```sh
curl http://localhost:8000/tokens/generate \
  -H "Content-Type: application/json" \
  -d '{"secret_key": "dac86b1a29ab82edc5fbbc41ec9530f6", "count": 1, "token_type": "ADD_TIME", "value": 7}'
```

```json
{ "token": "082162833", "updated_count": 2 }
```

### Decoding a token

```sh
curl http://localhost:8000/tokens/decode \
  -H "Content-Type: application/json" \
  -d '{"secret_key": "dac86b1a29ab82edc5fbbc41ec9530f6", "count": 1, "token": "082162833"}'
```

```json
{
  "token_type": "ADD_TIME",
  "value": 7.0,
  "updated_count": 2,
  "updated_used_counts": [0, 1, 2]
}
```

## Development

The webserver is developed in the [OpenPAYGO-python](https://github.com/EnAccess/OpenPAYGO-python) repository, in the [`webserver`](https://github.com/EnAccess/OpenPAYGO-python/tree/main/webserver) folder.

```sh
git clone https://github.com/EnAccess/OpenPAYGO-python.git
cd OpenPAYGO-python
```

### Running from source

From the `webserver` folder, with [`uv`](https://docs.astral.sh/uv/) installed:

```sh
uv sync
uv run pytest
uv run uvicorn main:app --app-dir src --reload
```

### Building the Docker image

From the root of the repository, as the image includes the library:

```sh
docker build -f webserver/Dockerfile -t openpaygo-webserver .
docker run --rm -p 127.0.0.1:8000:8000 openpaygo-webserver
```
