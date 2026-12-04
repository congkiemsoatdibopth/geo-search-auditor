import asyncio
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from .auditor import run_geo_audit
from .models import GeoAuditReport

app = typer.Typer(
    name="geo-audit",
    help="Audit any URL for Generative Engine Optimization (GEO) & AI Search readiness.",
    add_completion=False,
)
console = Console()


def render_report(report: GeoAuditReport) -> None:
    score_color = "green" if report.geo_score >= 80 else "yellow" if report.geo_score >= 50 else "red"

    console.print()
    console.print(
        Panel.fit(
            f"[bold]Target:[/bold] {report.target_url}\n"
            f"[bold]HTTP Status:[/bold] {report.http_status}   "
            f"[bold]GEO Readiness Score:[/bold] [{score_color} bold]{report.geo_score}/100[/{score_color} bold]",
            title="🔍 GEO & AI Search Readiness Report",
            border_style=score_color,
        )
    )

    # 1. AI Crawler Access Table
    bot_table = Table(title="🤖 AI Crawler Permissions (robots.txt)", show_header=True, header_style="bold cyan")
    bot_table.add_column("Bot Name", style="bold")
    bot_table.add_column("Access")
    bot_table.add_column("Matched Rule", style="dim")

    for bot in report.ai_bots:
        status_str = "[green]✔ Allowed[/green]" if bot.allowed else "[red]✖ Blocked[/red]"
        bot_table.add_row(bot.bot_name, status_str, bot.rule_matched or "-")
    console.print(bot_table)

    # 2. AI Standards & Content Extraction Table
    meta_table = Table(title="📄 AI Standards & Content Extractability", show_header=True, header_style="bold magenta")
    meta_table.add_column("Metric", style="bold")
    meta_table.add_column("Result")

    llms_str = (
        f"[green]✔ Found[/green] ({report.llms_txt.line_count} lines, H1: {'Yes' if report.llms_txt.has_h1_title else 'No'})"
        if report.llms_txt.exists
        else "[yellow]✖ Missing (/llms.txt)[/yellow]"
    )
    llms_full_str = (
        f"[green]✔ Found[/green] ({report.llms_full_txt.line_count} lines)"
        if report.llms_full_txt.exists
        else "[dim]Not present (/llms-full.txt)[/dim]"
    )
    schema_str = (
        f"[green]{report.content.json_ld_blocks} block(s)[/green] ({', '.join(report.content.schema_types)})"
        if report.content.json_ld_blocks > 0
        else "[red]None detected[/red]"
    )

    meta_table.add_row("/llms.txt", llms_str)
    meta_table.add_row("/llms-full.txt", llms_full_str)
    meta_table.add_row("JSON-LD Schema", schema_str)
    meta_table.add_row("Extracted Words", f"{report.content.word_count:,} words")
    meta_table.add_row("Text / HTML Ratio", f"{report.content.text_to_html_ratio}% ({report.content.raw_html_bytes:,} bytes raw)")
    meta_table.add_row("Page Title", report.content.title or "[red]Missing[/red]")
    console.print(meta_table)

    # 3. Actionable Recommendations
    if report.recommendations:
        rec_lines = "\n".join([f"• {r}" for r in report.recommendations])
        console.print(Panel(rec_lines, title="💡 Actionable GEO Recommendations", border_style="yellow"))
    else:
        console.print(Panel("[green]Excellent! No major GEO blockers detected.[/green]", title="💡 Status", border_style="green"))


@app.command()
def audit(
    url: str = typer.Argument(..., help="Target URL to audit (e.g., https://example.com)"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Export full audit report to JSON file"),
    timeout: float = typer.Option(10.0, "--timeout", "-t", help="HTTP request timeout in seconds"),
) -> None:
    """Run a GEO & AI Search readiness audit on a webpage."""
    with console.status(f"[bold cyan]Auditing {url}...[/bold cyan]"):
        try:
            report = asyncio.run(run_geo_audit(url, timeout=timeout))
        except Exception as exc:
            console.print(f"[bold red]Error auditing {url}:[/bold red] {exc}")
            raise typer.Exit(code=1)

    render_report(report)

    if output:
        output.write_text(report.model_dump_json(indent=2), encoding="utf-8")
        console.print(f"\n[bold green]✔ JSON report saved to:[/bold green] {output}")


if __name__ == "__main__":
    app()
