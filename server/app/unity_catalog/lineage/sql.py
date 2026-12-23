"""Databricks SQL lineage queries, independent of metadata enrichment."""

from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import closing
from contextvars import copy_context
from threading import Event, Lock

from app.unity_catalog.sql_warehouse.client import (
    DatabricksSqlClient,
    DatabricksSqlError,
    TruncatedSqlPage,
)

# Projected event fields allow large pages while wide identifiers may still need smaller reads.
_PAGE_SIZE = 53_000
_MIN_PAGE_SIZE = 500
_PARTITIONS = 4
_Row = dict[str, str | None]


class DatabricksSqlLineageAdapter:
    def __init__(
        self,
        client: DatabricksSqlClient,
        *,
        maximum_rows: int = 50000,
        timeout_seconds: int = 300,
        new_client: Callable[[Event], DatabricksSqlClient] | None = None,
    ):
        # Lineage windows retain their own limits even when sharing a statement transport.
        self.client = client
        self.maximum_rows = maximum_rows
        self.timeout_seconds = timeout_seconds
        self.new_client = new_client

    def system_pages(
        self,
        phase: str,
        start: str,
        end: str,
        catalogs: list[str],
        *,
        table_records: int = 0,
    ) -> Iterator[list[_Row]]:
        # Fixed, read-only system-table queries retain event context without inferring dependencies from SQL text.
        if phase not in {"table_lineage", "column_lineage"}:
            raise ValueError("Unknown system table")
        if not catalogs:
            return
        scope_params = [
            {"name": f"catalog_{index}", "value": name, "type": "STRING"}
            for index, name in enumerate(catalogs)
        ]
        markers = ", ".join(":" + item["name"] for item in scope_params)
        extra = f" AND source_table_catalog IN ({markers}) AND target_table_catalog IN ({markers})"
        keys = [
            "event_time",
            "source_table_catalog",
            "source_table_schema",
            "source_table_name",
            "target_table_catalog",
            "target_table_schema",
            "target_table_name",
            "workspace_id",
            "entity_type",
            "entity_id",
            "event_id",
        ]
        if phase == "column_lineage":
            keys += ["source_column_name", "target_column_name"]
        # Keep every field used for endpoint resolution, event identity and evidence.
        fields = ", ".join(keys)
        query = (
            f"SELECT {fields} FROM system.access.{phase} "
            "WHERE event_date >= DATE_SUB(CAST(:window_start AS DATE), 1) "
            "AND event_date <= DATE_ADD(CAST(:window_end AS DATE), 1) "
            "AND event_time >= :window_start AND event_time < :window_end"
            f"{extra}"
        )
        parameters = [
            {"name": "window_start", "value": start + "Z", "type": "TIMESTAMP"},
            {"name": "window_end", "value": end + "Z", "type": "TIMESTAMP"},
        ] + scope_params
        # Only fan out large column windows. A busy table phase is a hint, never a filter.
        order = f" ORDER BY {fields}"
        if (
            phase != "column_lineage"
            or self.new_client is None
            or self.maximum_rows < _PARTITIONS * _PAGE_SIZE
            or table_records < _PAGE_SIZE // _PARTITIONS
        ):
            yield from self._pages(self.client, query + order, parameters)
            return
        yield from self._column_partitions(query, order, parameters, self.new_client)

    def _column_partitions(
        self,
        query: str,
        order: str,
        parameters: list[dict[str, str]],
        new_client: Callable[[Event], DatabricksSqlClient],
    ) -> Iterator[list[_Row]]:
        # All workers share one phase budget. No partial partition authorizes a checkpoint.
        stop = Event()
        lock = Lock()
        remaining = self.maximum_rows

        def read(part: int) -> list[_Row]:
            nonlocal remaining
            # A stable bucket keeps each record in one ordered stream, even when keys collide.
            predicate = f" AND pmod(hash(source_table_name,target_table_name,source_column_name,target_column_name), {_PARTITIONS}) = {part}"
            rows: list[_Row] = []
            with closing(new_client(stop)) as client:
                for page in self._pages(client, query + predicate + order, parameters):
                    with lock:
                        remaining -= len(page)
                        if remaining < 0:
                            raise DatabricksSqlError("incomplete_results")
                    rows.extend(page)
            return rows

        # Preserve log attribution, join every reader and stop sibling requests on failure.
        with ThreadPoolExecutor(max_workers=_PARTITIONS) as pool:
            try:
                futures = [
                    pool.submit(copy_context().run, read, i) for i in range(_PARTITIONS)
                ]
                for future in as_completed(futures):
                    future.result()
                for future in futures:
                    yield future.result()
            finally:
                stop.set()

    def _pages(
        self, client: DatabricksSqlClient, query: str, parameters: list[dict[str, str]]
    ) -> Iterator[list[_Row]]:
        # Each partition retries a truncated page at its own last complete offset.
        offset = 0
        page_size = min(_PAGE_SIZE, max(1, self.maximum_rows))
        while True:
            # One extra record distinguishes an exact fit from an incomplete extraction.
            limit = min(page_size, self.maximum_rows - offset + 1)
            try:
                rows = client.execute(
                    f"{query} LIMIT {limit} OFFSET {offset}",
                    parameters,
                    maximum_rows=limit,
                    timeout_seconds=self.timeout_seconds,
                )
            except TruncatedSqlPage:
                # A partial response contributes nothing. Retry the same offset or fail closed.
                if limit <= _MIN_PAGE_SIZE:
                    raise
                page_size = max(_MIN_PAGE_SIZE, limit // 2)
                continue
            offset += len(rows)
            if offset > self.maximum_rows:
                raise DatabricksSqlError("incomplete_results")
            yield rows
            if len(rows) < limit:
                return
