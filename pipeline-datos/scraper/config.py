"""
config.py
---------
Scraper configuration schemas using dataclasses.
Supports both HTML (BeautifulSoup) and REST API scrapers.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass
class PaginationConfig:
    type: str = "none"          # none | query_param | path | offset | cursor | next_link
    param: str = "page"         # query param name for page-based pagination
    start: int = 1
    max_pages: int = 10
    param_offset: str = "offset"
    param_limit: str = "limit"
    limit: int = 100
    max_records: int = 10_000
    next_link_selector: str = "a.next"   # CSS selector for "next page" link (HTML only)
    cursor_field: str = "next_cursor"    # JSON path to cursor in API responses


@dataclass
class RateLimitConfig:
    requests_per_second: float = 1.0
    min_delay: float = 1.0
    max_delay: float = 3.0


@dataclass
class SelectorField:
    selector: str
    attribute: str = "text"     # text | href | src | any HTML attribute
    transform: str = "none"     # none | strip | lower | upper | int | float


@dataclass
class AuthConfig:
    type: str = "none"          # none | bearer | api_key | basic
    env_var: str = ""           # environment variable holding the token/key
    header_name: str = "Authorization"
    query_param: str = ""       # use query param instead of header (api_key only)


@dataclass
class ScraperConfig:
    name: str
    type: str                   # html | api
    base_url: str
    output_file: str = "data/scraped.csv"
    pagination: PaginationConfig = field(default_factory=PaginationConfig)
    rate_limit: RateLimitConfig = field(default_factory=RateLimitConfig)
    headers: dict = field(default_factory=dict)
    respect_robots: bool = True

    # ── HTML-specific ───────────────────────────────────────────────────────────
    container_selector: str = ""
    fields: dict[str, SelectorField] = field(default_factory=dict)

    # ── API-specific ────────────────────────────────────────────────────────────
    auth: AuthConfig = field(default_factory=AuthConfig)
    data_path: str = ""                      # dot-notation path to the records array
    fields_mapping: dict[str, str] = field(default_factory=dict)  # output_col: json_path
    extra_params: dict = field(default_factory=dict)

    # ── Cleaning ──────────────────────────────────────────────────────────────
    auto_clean: bool = True

    @classmethod
    def from_json(cls, path: str | Path) -> "ScraperConfig":
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        pagination = PaginationConfig(**data.pop("pagination", {}))
        rate_limit = RateLimitConfig(**data.pop("rate_limit", {}))
        auth = AuthConfig(**data.pop("auth", {}))

        raw_fields = data.pop("fields", {})
        fields: dict[str, SelectorField] = {}
        for key, val in raw_fields.items():
            if isinstance(val, dict):
                fields[key] = SelectorField(**val)
            else:
                fields[key] = SelectorField(selector=str(val))

        return cls(
            pagination=pagination,
            rate_limit=rate_limit,
            auth=auth,
            fields=fields,
            **data,
        )
