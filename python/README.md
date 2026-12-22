# i6 API example client (Python)

[`main.py`](main.py) calls the i6 platform with client packages (`echo_alpha`,
`echo_beta`) that
[openapi-python-client](https://github.com/openapi-generators/openapi-python-client)
generates from the per-API OpenAPI documents:

```python
base_url = os.environ.get("I6_BASE_URL", "https://localhost:8443")
alpha = EchoAlphaClient(base_url=f"{base_url}/echo-alpha")
beta = EchoBetaClient(base_url=f"{base_url}/echo-beta")

# Repeat a message three times.
reply = echo.sync(client=alpha, body=EchoRequest(message="hello ", repeat=3))
if not isinstance(reply, EchoResponse):
    sys.exit(f"Unexpected reply: {reply}")
print(reply.message)
```

Declared errors are returned, not raised, so `match` or `isinstance` tells them
apart:

```python
match echo.sync(client=alpha, body=EchoRequest(message="top secret plans")):
    case EchoResponse(message=message):
        print(message)
    case ForbiddenWord(word=word):
        print(f'"{word}" is not allowed')
```

## Run it

Needs [uv](https://docs.astral.sh/uv/) (it installs Python 3.12+ if needed).

```sh
uv run main.py        # $I6_BASE_URL, else https://localhost:8443
```

A private CA is trusted with `SSL_CERT_FILE=/path/ca.pem`, which replaces the
system roots (`REQUESTS_CA_BUNDLE` is ignored). The clients use a plain
`httpx2.Client`, so the connection is HTTP/1.1; HTTP/2 needs httpx2's `h2`
extra. An unexpected reply or an unreachable platform exits with 1.

## Use it in your own project

1. Generate a client per API. The generator can fetch the document itself:

   ```sh
   SSL_CERT_FILE=/path/to/ca.pem uvx openapi-python-client==0.30.0 generate \
     --url https://localhost:8443/echo-alpha/openapi.json \
     --meta uv --output-path generated/echo-alpha-client
   ```

   Pass `--config` with this repository's
   [`echo-alpha.yaml` and `echo-beta.yaml`](../tools/python/) to get the package
   and class names `main.py` uses.
2. Copy [`main.py`](main.py) next to it.
3. Add the generated clients as path dependencies, as in
   [`pyproject.toml`](pyproject.toml).

## Layout

```
python/
  main.py                        the example
  pyproject.toml, uv.lock        dependencies: the two generated clients
  generated/echo-alpha-client/   generated project, package `echo_alpha` (do not edit)
  generated/echo-beta-client/    generated project, package `echo_beta` (do not edit)
```

## Regenerating

[`../tools/python/`](../tools/python/) is a separate uv project that pins
openapi-python-client `0.30.0` and the ruff `0.17.8` it runs as a post-hook, with
one config per API (package names, and names for the `Transform` steps). From there:

```sh
uv run fetch_spec.py --proxy https://localhost:8443
uv run generate.py                  # ../../openapi/<api>.openapi.json -> ../../python/generated/<api>-client/
uv run ruff check . ../../python    # lint the tooling and main.py
```

Two runs give identical output. `main.py` also passes `ruff format --check` and,
from `python/`, `uv run --with mypy mypy --strict main.py`.

## Findings: openapi-python-client 0.30.0 and the per-API documents

The example shows only a small part of this. Generation passes
with `--fail-on-warning` and no output beyond
`Generating .../echo-alpha-client`.

- **Operation modules (no tags).** Untagged operations go to `api.default`:
  `echo_alpha.api.default.echo`, `echo_beta.api.default.transform`.
- **`style` enum.** `EchoStyle(StrEnum)` with `PLAIN`/`SHOUT`/`WHISPER`; the
  `allOf: [$ref EchoStyle]` wrapper with `default: "plain"` doesn't hurt:
  `style: EchoStyle | Unset = EchoStyle.PLAIN`.
- **Defaults are materialised and always sent.** `repeat: int | Unset = 1`, so
  `EchoRequest(message="x").to_dict()` is
  `{'message': 'x', 'repeat': 1, 'style': 'plain'}`. `from_dict` doesn't apply
  them (a missing key stays `UNSET`).
- **`Transform` union (oneOf, no discriminator, externally tagged).** Each
  anonymous member becomes a class named by position, `TransformType0..3`;
  `class_overrides` in `tools/python/echo-beta.yaml` names them `ReverseStep`,
  `CaseStep`, `ReplaceStep` and `TruncateStep`. There is no `Transform` alias:
  `TransformRequest.steps` is
  `list[CaseStep | ReplaceStep | ReverseStep | TruncateStep]`.
  Decoding tries each class's `from_dict` in order and keeps the first that
  doesn't raise; that is correct here because each requires its own key.
  `AppliedStep.step` has the same union, so `match` works on it, and an applied
  step equals the step sent (attrs equality). `kind` is `StepKind(StrEnum)`.
- **Renamed properties.** `replace.from` is `Replace.from_` (a keyword).
- **`stats` map.** `TransformResponseStats` with
  `additional_properties: dict[str, int]` plus `__getitem__`/`__contains__`;
  no fields.
- **Typed errors per status (one schema each).** `sync_detailed` returns
  `Response[EchoResponse | ValidationError | ForbiddenWord | QuotaExceeded | NotFound | ... | UnknownError]`
  (12 types for echo, 11 for transform). `_parse_response` switches on the
  status and calls exactly one `from_dict`: 400 → `ValidationError`, 422 →
  `ForbiddenWord` (echo) / `ResultTooLarge` (transform), 429 →
  `QuotaExceeded`, 404/413/415/500/502/503/504 → their single type, any other
  4xx/5xx → `UnknownError`. The static type of
  `parsed` is still the whole union (Python can't tie it to the status), so
  callers narrow with `isinstance`; at runtime it always matches. Each
  error's `code` is a one-value `StrEnum` (`ForbiddenWordCode.FORBIDDENWORD`)
  that compares equal to its string. No exceptions are raised for documented
  errors. `sync()`, which `main.py` uses, returns the same union without the
  status.
- **`UnknownError` (open fallback).** `code: str`, `message: str` plus
  `additional_properties: dict[str, Any]` with `__getitem__`/`__contains__`:
  extra members are kept (verified: a 400 on `info` gives
  `additional_properties == {"field": "", "reason": "empty path segment"}`).
  The typed errors are closed: `from_dict` drops unknown members.
- **`raise_on_unexpected_status`.** Only reachable for statuses outside 200
  and 4xx/5xx (e.g. 3xx), since `4XX`/`5XX` map to `UnknownError`. A non-JSON
  body raises `JSONDecodeError` (a `ValueError`) inside the generated call.
- **`x-amzn-errortype` and `Retry-After`.** Declared in the documents
  (per-status `enum`; the 429's `Retry-After` required, integer ≥ 1), but
  openapi-python-client does not generate response headers. With
  `sync_detailed` both are on `Response.headers` as raw strings.
- **Retryable (`x-i6-error: {retryable, retry_after}`).** Ignored by the
  generator, and the client never retries; only the docstring text in the
  operation description survives.
- **Unsigned ranges.** `int64` + `minimum: 0` (+ `maximum: 4294967295`) are
  plain `int`; no range checks: `EchoRequest(message="m", repeat=0)` is sent
  and the server answers 400 `ValidationError` (`repeat`,
  `must be at least 1, got 0`). String lengths aren't checked either:
  `Replace(from_="", ...)` is sent and refused with field
  `steps[0].replace.from`.
- **Same-named types in each package.** Both packages define
  `UnknownError`, `ValidationError`, `InfoResponse` etc. as unrelated classes;
  import each from its own package.
- **Unused model.** `MethodNotAllowed` is generated from `components` but no
  operation references it.
