"""
api_scraper.py
--------------
REST API scraper with support for:
  - Auth: Bearer token, API key (header or query param), Basic
  - Pagination: page-based, offset/limit, cursor
  - JSON path extraction for nested responses
"""
from __future__ import annotations

import logging
import os
import time
from typing import Any

import pandas as pd
import requests
from rich.console import Console
from rich.progress import BarColumn, Progress, SpinnerColumn, TextColumn

from .config import ScraperConfig

console = Console()
logger = logging.getLogger(__name__)


def _get_nested(data: Any, path: str) -> Any:
    """Extract a value from a nested structure using dot-notation path."""
    if not path:
        return data
    for key in path.split("."):
        if isinstance(data, dict):
            data = data.get(key)
        elif isinstance(data, list) and key.isdigit():
            data = data[int(key)]
        else:
            return None
    return data


class APIScraper:
    def __init__(self, config: ScraperConfig) -> None:
        self.config = config
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/json",
            "Content-Type": "application/json",
        })
        self.session.headers.update(config.headers)
        self._setup_auth()

    # ── Auth ────────────────────────────────────────────────────────────────

    def _setup_auth(self) -> None:
        auth = self.config.auth
        if auth.type == "none" or not auth.env_var:
            return
        token = os.environ.get(auth.env_var, "")
        if not token:
            logger.warning("Variable de entorno '%s' no encontrada.", auth.env_var)
            return
        if auth.type == "bearer":
            self.session.headers["Authorization"] = f"Bearer {token}"
        elif auth.type == "api_key":
            if auth.header_name:
                self.session.headers[auth.header_name] = token
        elif auth.type == "basic":
            import base64
            self.session.headers["Authorization"] = "Basic " + base64.b64encode(token.encode()).decode()

    # ── HTTP ─────────────────────────────────────────────────────────────────

    def _get(self, params: dict) -> Any | None:
        all_params = {**self.config.extra_params, **params}
        auth = self.config.auth
        if auth.type == "api_key" and auth.query_param:
            token = os.environ.get(auth.env_var, "")
            all_params[auth.query_param] = token
        try:
            resp = self.session.get(self.config.base_url, params=all_params, timeout=30)
            if resp.status_code == 429:
                wait = int(resp.headers.get("Retry-After", 60))
                console.print(f"[yellow]Rate-limited. Esperando {wait}s…[/yellow]")
                time.sleep(wait)
                resp = self.session.get(self.config.base_url, params=all_params, timeout=30)
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException as exc:
            logger.error("API error: %s", exc)
            return None

    # ── Extraction ───────────────────────────────────────────────────────────

    def _to_records(self, data: Any) -> list[dict]:
        items = _get_nested(data, self.config.data_path) if self.config.data_path else data
        if not isinstance(items, list):
            return []
        if not self.config.fields_mapping:
            return [i for i in items if isinstance(i, dict)]
        return [
            {col: _get_nested(item, path) for col, path in self.config.fields_mapping.items()}
            for item in items
            if isinstance(item, dict)
        ]

    # ── Pagination strategies ─────────────────────────────────────────────────────────

    def _scrape_none(self) -> list[dict]:
        data = self._get({})
        return self._to_records(data) if data is not None else []

    def _scrape_page(self) -> list[dict]:
        pg = self.config.pagination
        records: list[dict] = []
        for page in range(pg.start, pg.start + pg.max_pages):
            data = self._get({pg.param: page})
            if data is None:
                break
            batch = self._to_records(data)
            if not batch:
                break
            records.extend(batch)
            console.print(f"  [green]Página {page}:[/green] {len(batch)} registros (total: {len(records)})")
            if len(records) >= pg.max_records:
                break
            time.sleep(1.0 / max(self.config.rate_limit.requests_per_second, 0.1))
        return records

    def _scrape_offset(self) -> list[dict]:
        pg = self.config.pagination
        records: list[dict] = []
        offset = 0
        with Progress(SpinnerColumn(), TextColumn("[cyan]{task.description}"), BarColumn(), console=console) as progress:
            task = progress.add_task("Scrapeando API…", total=pg.max_records)
            while True:
                data = self._get({pg.param_offset: offset, pg.param_limit: pg.limit})
                if data is None:
                    break
                batch = self._to_records(data)
                if not batch:
                    break
                records.extend(batch)
                progress.update(task, completed=len(records), description=f"Offset {offset} | {len(records)} registros")
                if len(batch) < pg.limit or len(records) >= pg.max_records:
                    break
                offset += pg.limit
                time.sleep(1.0 / max(self.config.rate_limit.requests_per_second, 0.1))
        return records

    def _scrape_cursor(self) -> list[dict]:
        pg = self.config.pagination
        records: list[dict] = []
        cursor = None
        while True:
            params = {pg.param: cursor} if cursor else {}
            data = self._get(params)
            if data is None:
                break
            batch = self._to_records(data)
            records.extend(batch)
            cursor = _get_nested(data, pg.cursor_field)
            console.print(f"  [green]Batch:[/green] {len(batch)} registros | cursor: {str(cursor)[:40]}")
            if not cursor or len(records) >= pg.max_records:
                break
            time.sleep(1.0 / max(self.config.rate_limit.requests_per_second, 0.1))
        return records

    # ── Public API ─────────────────────────────────────────────────────────────

    def scrape(self) -> pd.DataFrame:
        pg_type = self.config.pagination.type
        dispatch = {
            "none": self._scrape_none,
            "page": self._scrape_page,
            "query_param": self._scrape_page,
            "offset": self._scrape_offset,
            "cursor": self._scrape_cursor,
        }
        records = dispatch.get(pg_type, self._scrape_none)()
        df = pd.DataFrame(records)
        console.print(f"\n[bold green]Scraping API completo:[/bold green] {len(df):,} registros")
        return df
