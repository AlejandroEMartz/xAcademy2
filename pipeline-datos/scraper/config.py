"""
config.py
---------
Scraper configuration schemas using dataclasses.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class PaginationConfig:
    type: str = "none"
    param: str = "page"
    start: int = 1
    max_pages: int = 10
    param_offset: str = "offset"
    param_limit: str = "limit"
    limit: int = 100
    max_records: int = 10_000
    next_link_selector: str = "a.next"
    cursor_field: str = "next_cursor"


@dataclass
class RateLimitConfig:
    requests_per_second: float = 1.0
    min_delay: float = 1.0
    max_delay: float = 3.0


@dataclass
class SelectorField:
    selector: str
    attribute: str = "text"
    transform: str = "none"


@dataclass
class AuthConfig:
    type: str = "none"
    env_var: str = ""
    header_name: str = "Authorization"
    query_param: str = ""


@dataclass
class ScraperConfig:
    name: str
    type: str
    base_url: str
    output_file: str = "data/scraped.csv"
    pagination: PaginationConfig = field(default_factory=PaginationConfig)
    rate_limit: RateLimitConfig = field(default_factory=RateLimitConfig)
    headers: dict = field(default_factory=dict)
    respect_robots: bool = True
    container_selector: str = ""
    fields: dict[str, SelectorField] = field(default_factory=dict)
    auth: AuthConfig = field(default_factory=AuthConfig)
    data_path: str = ""
    fields_mapping: dict[str, str] = field(default_factory=dict)
    extra_params: dict = field(default_factory=dict)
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
            fields[key] = SelectorField(**val) if isinstance(val, dict) else SelectorField(selector=str(val))

        return cls(pagination=pagination, rate_limit=rate_limit, auth=auth, fields=fields, **data)
