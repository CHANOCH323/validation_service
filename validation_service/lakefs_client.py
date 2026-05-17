from __future__ import annotations

import lakefs_sdk
from lakefs_sdk import Configuration

from validation_service.config import Settings, get_settings
from validation_service.models import ObjectRef


class LakeFSClient:
    """Thin wrapper around lakefs_sdk for listing and presigning objects."""

    def __init__(
        self,
        host: str | None = None,
        access_key_id: str | None = None,
        secret_access_key: str | None = None,
        app_settings: Settings | None = None,
    ) -> None:
        cfg = app_settings or get_settings()
        configuration = Configuration(
            host=host or cfg.lakefs_host,
            username=access_key_id or cfg.lakefs_access_key_id,
            password=secret_access_key or cfg.lakefs_secret(),
        )
        self._api = lakefs_sdk.ObjectsApi(lakefs_sdk.ApiClient(configuration))

    def list_objects(self, repository: str, ref: str, prefix: str = "") -> list[ObjectRef]:
        objects: list[ObjectRef] = []
        after: str | None = None

        while True:
            page = self._api.list_objects(
                repository=repository,
                ref=ref,
                prefix=prefix or None,
                presign=True,
                amount=1000,
                after=after,
            )
            for item in page.results or []:
                objects.append(
                    ObjectRef(
                        path=item.path,
                        presigned_url=item.physical_address,
                        size_bytes=item.size_bytes,
                    )
                )
            pagination = page.pagination
            if not pagination or not pagination.has_more:
                break
            after = pagination.next_offset

        return objects
