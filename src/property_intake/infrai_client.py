import asyncio
import base64
import os
from collections.abc import Mapping
from typing import Any
from urllib.parse import quote

import httpx


class InfraiError(Exception):
    def __init__(self, code: str, detail: object, status_code: int) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status_code = status_code


class InfraiClient:
    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str = "https://api.infrai.cc",
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        self._http = httpx.AsyncClient(
            base_url=base_url,
            headers={"Authorization": f"Bearer {self.api_key}"},
            transport=transport,
            timeout=30.0,
        )

    async def close(self) -> None:
        await self._http.aclose()

    async def _call(
        self,
        method: str,
        path: str,
        *,
        json: Mapping[str, object] | None = None,
        files: Mapping[str, tuple[str, bytes, str]] | None = None,
        data: Mapping[str, str] | None = None,
    ) -> dict[str, Any]:
        for attempt in range(4):
            response = await self._http.request(
                method=method, url=path, json=json, files=files, data=data
            )
            try:
                envelope = response.json()
            except ValueError:
                response.raise_for_status()
                raise RuntimeError("Infrai returned a non-JSON response")

            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                if response.status_code == 429 and attempt < 3:
                    retry_after = response.headers.get("Retry-After")
                    delay = float(retry_after) if retry_after else 0.25 * (2**attempt)
                    await asyncio.sleep(delay)
                    continue
                raise InfraiError(
                    str(error.get("code", "INFRAI_REQUEST_REJECTED")),
                    error,
                    response.status_code,
                )
            return dict(envelope.get("data") or {})
        raise RuntimeError("Retry loop ended unexpectedly")

    async def create_bucket(self, name: str) -> dict[str, Any]:
        return await self._call(
            "POST", "/v1/storage/bucket/create", json={"name": name}
        )

    async def put_object(
        self,
        bucket: str,
        key: str,
        content: bytes,
        content_type: str,
        idempotency_key: str,
    ) -> dict[str, Any]:
        path = f"/v1/storage/object/put/{quote(bucket, safe='')}/{quote(key, safe='')}"
        return await self._call(
            "PUT",
            path,
            json={
                "data_base64": base64.b64encode(content).decode("ascii"),
                "content_type": content_type,
                "idempotency_key": idempotency_key,
            },
        )

    async def resize_image(
        self, content: bytes, filename: str, content_type: str, width: int, height: int
    ) -> dict[str, Any]:
        return await self._call(
            "POST",
            "/v1/image/resize",
            files={"image": (filename, content, content_type)},
            data={
                "width": str(width),
                "height": str(height),
                "fit": "cover",
                "enlarge": "false",
                "format": "webp",
                "store": "true",
            },
        )

    async def compress_image(
        self, content: bytes, filename: str, content_type: str
    ) -> dict[str, Any]:
        return await self._call(
            "POST",
            "/v1/image/compress",
            files={"image": (filename, content, content_type)},
        )
