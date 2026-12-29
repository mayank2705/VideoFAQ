"""An in-memory stand-in for the Azure AI Search REST API, with its documented limits."""

import io
import json
import math
import re
from urllib.parse import unquote, urlsplit

import requests
import urllib3


class FakeAzure(requests.adapters.BaseAdapter):
    def __init__(self):
        super().__init__()
        self.schemas = {}
        self.documents = {}
        self.reject = False

    def close(self):
        pass

    def send(self, request, **_):
        path = unquote(urlsplit(request.url).path).rstrip("/")
        body = json.loads(request.body) if request.body else {}
        status, reply = self._answer(request.method, path, body)
        response = requests.Response()
        response.status_code = status
        response.request, response.url = request, request.url
        response.headers["Content-Type"] = "application/json"
        response.raw = urllib3.HTTPResponse(
            io.BytesIO(json.dumps(reply).encode()), preload_content=False
        )
        return response

    def _answer(self, method, path, body):
        if path == "/indexes" and method == "GET":
            return 200, {"value": [{"name": name} for name in self.schemas]}
        if path == "/indexes" and method == "POST":
            assert sum(bool(f.get("key")) for f in body["fields"]) == 1
            self.schemas[body["name"]] = {f["name"]: f for f in body["fields"]}
            self.documents[body["name"]] = {}
            return 201, body
        name = re.match(r"/indexes\('([^']+)'\)", path)[1]
        if path.endswith("search.index"):
            return 200, {"value": [self._write(name, d) for d in body["value"]]}
        assert path.endswith("search.post.search"), path
        return 200, {"value": self._search(name, body)}

    def _write(self, name, document):
        schema, stored = self.schemas[name], self.documents[name]
        action = document.pop("@search.action")
        key = document["chunk_id"]
        assert re.fullmatch(r"[\w=-]+", key, re.ASCII), f"Invalid key {key}"
        if action == "delete":
            stored.pop(key, None)
        else:
            assert set(document) <= set(schema), "Unknown field"
            for field, value in document.items():
                if schema[field]["type"].startswith("Collection("):
                    assert isinstance(value, list), f"{field} must be a list"
            size = schema["embedding"]["dimensions"]
            assert len(document["embedding"]) == size
            if not self.reject:
                stored[key] = document
        ok = not self.reject
        return {
            "key": key,
            "status": ok,
            "errorMessage": None if ok else "quota exceeded",
            "statusCode": 200 if ok else 503,
        }

    def _search(self, name, body):
        (query,) = body["vectorQueries"]
        assert query["kind"] == "vector" and query["fields"] == "embedding"
        documents = list(self.documents[name].values())
        if body.get("filter"):
            assert self.schemas[name]["video_id"]["filterable"]
            ids = re.findall(r"video_id eq '((?:[^']|'')*)'", body["filter"])
            allowed = {i.replace("''", "'") for i in ids}
            documents = [d for d in documents if d["video_id"] in allowed]
        found = []
        for document in documents:
            a, b = query["vector"], document["embedding"]
            cosine = sum(x * y for x, y in zip(a, b, strict=True)) / (
                math.hypot(*a) * math.hypot(*b)
            )
            visible = {k: v for k, v in document.items() if k != "embedding"}
            found.append(visible | {"@search.score": 1 / (1 + 1 - cosine)})
        found.sort(key=lambda d: -d["@search.score"])
        return found[: min(query["k"], body["top"])]
