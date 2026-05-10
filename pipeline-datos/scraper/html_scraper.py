"""
html_scraper.py
---------------
Static-page scraper using requests + BeautifulSoup.
Respects robots.txt, rotates User-Agents and applies configurable rate limiting.
"""
from __future__ import annotations

import logging
import random
import time
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import pandas as pd
import requests
from bs4 import BeautifulSoup
from rich.console import Console
from rich.progress import BarColumn, Progress, SpinnerColumn, TextColumn

from .config import ScraperConfig, SelectorField

console = Console()
logger = logging.getLogger(__name__)

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:124.0) Gecko/20100101 Firefox/124.0",
]


class HTMLScraper:
    def __init__(self, config: ScraperConfig) -> None:
        self.config = config
        self.session = requests.Session()
        self._robots_cache: dict[str, RobotFileParser] = {}
        self._setup_session()

    # ── Setup ────────────────────────────────────────────────────────────────

    def _setup_session(self) -> None:
        default_headers = {
            "User-Agent": random.choice(USER_AGENTS),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "es-AR,es;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
        }
        default_headers.update(self.config.headers)
        self.session.headers.update(default_headers)

    # ── robots.txt ──────────────────────────────────────────────────────────────

    def _can_fetch(self, url: str) -> bool:
        if not self.config.respect_robots:
            return True
        parsed = urlparse(url)
        robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
        if robots_url not in self._robots_cache:
            rp = RobotFileParser()
            rp.set_url(robots_url)
            try:
                rp.read()
            except Exception:
                self._robots_cache[robots_url] = None  # type: ignore
                return True
            self._robots_cache[robots_url] = rp
        rp = self._robots_cache[robots_url]
        return rp.can_fetch("*", url) if rp else True

    # ── HTTP ─────────────────────────────────────────────────────────────────

    def _rate_limit(self) -> None:
        delay = random.uniform(self.config.rate_limit.min_delay, self.config.rate_limit.max_delay)
        time.sleep(delay)

    def _get_page(self, url: str) -> BeautifulSoup | None:
        if not self._can_fetch(url):
            console.print(f"[yellow]⚠ robots.txt bloquea: {url}[/yellow]")
            return None
        try:
            resp = self.session.get(url, timeout=30)
            if resp.status_code == 429:
                wait = int(resp.headers.get("Retry-After", 60))
                console.print(f"[yellow]Rate-limited. Esperando {wait}s…[/yellow]")
                time.sleep(wait)
                resp = self.session.get(url, timeout=30)
            resp.raise_for_status()
            return BeautifulSoup(resp.text, "lxml")
        except requests.RequestException as exc:
            logger.warning("Error fetching %s: %s", url, exc)
            return None

    # ── Extraction ───────────────────────────────────────────────────────────

    def _extract_field(self, container: BeautifulSoup, fd: SelectorField) -> str:
        el = container.select_one(fd.selector)
        if el is None:
            return ""
        val = el.get_text(separator=" ", strip=True) if fd.attribute == "text" else str(el.get(fd.attribute, ""))
        transforms = {
            "strip": lambda v: v.strip(),
            "lower": lambda v: v.lower(),
            "upper": lambda v: v.upper(),
            "int": lambda v: v.strip().replace(".", "").replace(",", ""),
            "float": lambda v: v.strip().replace(",", "."),
        }
        return transforms.get(fd.transform, lambda v: v)(val)

    def _extract_items(self, soup: BeautifulSoup) -> list[dict]:
        items = []
        for container in soup.select(self.config.container_selector):
            row = {col: self._extract_field(container, fd) for col, fd in self.config.fields.items()}
            if any(v for v in row.values()):
                items.append(row)
        return items

    def _next_link(self, soup: BeautifulSoup, current_url: str) -> str | None:
        sel = self.config.pagination.next_link_selector
        el = soup.select_one(sel) if sel else None
        if el and el.get("href"):
            return urljoin(current_url, str(el["href"]))
        return None

    # ── Build page URL ──────────────────────────────────────────────────────────

    def _page_url(self, page: int) -> str:
        pg = self.config.pagination
        base = self.config.base_url
        if pg.type == "query_param":
            sep = "&" if "?" in base else "?"
            return f"{base}{sep}{pg.param}={page}"
        if pg.type == "path":
            return f"{base.rstrip('/')}/{page}"
        return base

    # ── Public API ─────────────────────────────────────────────────────────────

    def scrape(self) -> pd.DataFrame:
        all_items: list[dict] = []
        pg = self.config.pagination
        max_pages = pg.max_pages

        with Progress(SpinnerColumn(), TextColumn("[cyan]{task.description}"), BarColumn(), console=console) as progress:
            task = progress.add_task(f"Scrapeando '{self.config.name}'…", total=max_pages)
            current_url: str | None = self._page_url(pg.start)

            for page_num in range(pg.start, pg.start + max_pages):
                if not current_url:
                    break

                progress.update(task, description=f"Página {page_num} | {current_url[:70]}")
                soup = self._get_page(current_url)
                if soup is None:
                    break

                items = self._extract_items(soup)
                if not items:
                    console.print(f"  [yellow]Sin resultados en página {page_num}. Fin.[/yellow]")
                    break

                all_items.extend(items)
                console.print(f"  [green]Página {page_num}:[/green] {len(items)} registros (total: {len(all_items)})")
                progress.advance(task)

                if pg.type == "none":
                    break
                if pg.type == "next_link":
                    current_url = self._next_link(soup, current_url)
                else:
                    current_url = self._page_url(page_num + 1)

                self._rate_limit()

        df = pd.DataFrame(all_items)
        console.print(f"\n[bold green]Scraping HTML completo:[/bold green] {len(df):,} registros")
        return df
