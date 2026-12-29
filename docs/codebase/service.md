# Optional HTTP application

[src/videofaq/service.py](../../src/videofaq/service.py)

Request limits size and result count. create_app validates configured token mappings and registers synchronous search and ask handlers. execute resolves server-owned scope before opening a per-request collection. health checks process liveness, ready checks file presence. The async invalid handler only builds an error response.

**Example**  POST /search without token → 401

**Imports**  .answers, .api, .models, collections.abc, fastapi, fastapi.exceptions, fastapi.responses, fastapi.security, pathlib, pydantic, secrets, sqlite3. See the [import legend](index.md) for their roles.

**Imported by**  External callers, scripts or tests.

## Breakpoints and signatures

All operations are synchronous except functions explicitly marked async. Pydantic models accept the listed keyword fields plus inherited fields. An omitted return annotation means the type must be inferred. Protocol methods describe requirements on the injected object. Step into its concrete implementation.

Definition | Inputs or fields | Return or bases | Decorators and principal calls
---|---|---|---
[Request L15](../../src/videofaq/service.py#L15) | `question: str, top_k: int, video_ids: list[str] \| None` | `BaseModel` | `—`
[create_app L22](../../src/videofaq/service.py#L22) | `tenants: Mapping[str, tuple[Path, Sequence[str]]]` | `inferred` | `FastAPI, api.exception_handler, api.get, Security, api.post, any, ValueError, JSONResponse, tenants.items, HTTPException`
[async create_app.invalid L38](../../src/videofaq/service.py#L38) | `request, exc` | `inferred` | `@api.exception_handler(RequestValidationError), api.exception_handler, JSONResponse`
[create_app.execute L41](../../src/videofaq/service.py#L41) | `request, authorization, ask` | `inferred` | `tenants.items, HTTPException, compare_digest, authorization.encode, ('Bearer ' + token).encode, path.is_file, VideoFAQ, app.search, app.ask`
[create_app.health L63](../../src/videofaq/service.py#L63) | `—` | `inferred` | `@api.get('/health'), api.get`
[create_app.ready L67](../../src/videofaq/service.py#L67) | `—` | `inferred` | `@api.get('/ready'), api.get, tenants.values, path.is_file, HTTPException`
[create_app.search L76](../../src/videofaq/service.py#L76) | `request: Request, authorization: HTTPAuthorizationCredentials \| None=bearer` | `list[SearchResult]` | `@api.post('/search'), api.post, execute`
[create_app.ask L82](../../src/videofaq/service.py#L82) | `request: Request, authorization: HTTPAuthorizationCredentials \| None=bearer` | `Answer` | `@api.post('/ask'), api.post, execute`

## Independent check

Run `python -m pytest tests/test_platform.py -q -rs` from the checkout. Stop on the first executable line of the relevant definition. Inspect arguments, then step over the call and compare the example above. An optional dependency skip leaves that path unverified.

An open per request costs latency. Use a trusted identity gateway and pool on a shared database when concurrency justifies it. Readiness does not validate every table.

**Interview prompt**  Why avoid sharing a SQLite handle across request threads?
