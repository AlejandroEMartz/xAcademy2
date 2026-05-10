"""
run_scraper.py
--------------
CLI orchestrator for the web scraper.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box

from scraper.config import ScraperConfig
from scraper.html_scraper import HTMLScraper
from scraper.api_scraper import APIScraper
from scraper.cleaner import inferir_y_limpiar

console = Console()


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="run_scraper", description="Scraper configurable (HTML y API REST) → genera CSV.")
    p.add_argument("--config", "-c", required=True, metavar="CONFIG_JSON")
    p.add_argument("--output", "-o", default=None, metavar="CSV")
    p.add_argument("--pipeline", "-p", action="store_true")
    p.add_argument("--pipeline-output", default="output/", metavar="CARPETA")
    p.add_argument("--target", default=None, metavar="COLUMNA")
    p.add_argument("--no-clean", action="store_true")
    return p


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    config_path = Path(args.config)
    if not config_path.exists():
        console.print(f"[red]Config no encontrada: {config_path}[/red]")
        sys.exit(1)

    console.print(Panel.fit(f"[bold cyan]Web Scraper[/bold cyan]\n[dim]Config:[/dim] {config_path}", border_style="cyan"))

    config = ScraperConfig.from_json(config_path)
    console.print(f"[dim]Scraper:[/dim] [bold]{config.name}[/bold]  |  Tipo: [bold]{config.type}[/bold]  |  URL: {config.base_url}")

    output_path = Path(args.output) if args.output else Path(config.output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    scraper_cls = {"html": HTMLScraper, "api": APIScraper}.get(config.type)
    if scraper_cls is None:
        console.print(f"[red]Tipo de scraper desconocido: '{config.type}'. Usar 'html' o 'api'.[/red]")
        sys.exit(1)

    df = scraper_cls(config).scrape()

    if df.empty:
        console.print("[red]Sin datos scrapeados. Revisá la configuración.[/red]")
        sys.exit(1)

    if not args.no_clean:
        console.print("[dim]Limpiando y normalizando datos…[/dim]")
        df = inferir_y_limpiar(df)

    df.to_csv(output_path, index=False, encoding="utf-8-sig")

    t = Table(title="[bold cyan]Resultado del Scraping[/bold cyan]", box=box.ROUNDED, header_style="bold magenta")
    t.add_column("Métrica", style="cyan")
    t.add_column("Valor", justify="right")
    t.add_row("Registros scrapeados", f"{len(df):,}")
    t.add_row("Columnas", str(len(df.columns)))
    t.add_row("CSV guardado en", str(output_path))
    t.add_row("Tamaño archivo", f"{output_path.stat().st_size / 1024:.1f} KB")
    console.print(t)

    if args.pipeline:
        console.print(Panel.fit("[bold blue]Iniciando pipeline de análisis…[/bold blue]", border_style="blue"))
        cmd = [sys.executable, "run_pipeline.py", "--input", str(output_path), "--output", args.pipeline_output]
        if args.target:
            cmd += ["--target", args.target]
        subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()
