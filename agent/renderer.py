"""
Rich terminal rendering for the product report.
Panels, tables, progress bars, and formatted sections.
"""

from rich.console import Console
from rich.columns import Columns
from rich.panel import Panel
from rich.table import Table
from rich import box

from agent.schema import ProductReport

console = Console()


def _sentiment_style(sentiment: str) -> str:
    """Return Rich style for sentiment badge."""
    if sentiment == "positive":
        return "bold green"
    if sentiment == "negative":
        return "bold red"
    return "bold yellow"


def _score_bar(score: float, width: int = 10) -> str:
    """Render a text-based progress bar for 0–10 score."""
    filled = int(round(score / 10.0 * width))
    return "█" * filled + "░" * (width - filled)


def render_report(report: ProductReport) -> None:
    """
    Display the full ProductReport in the terminal using Rich:
    header panel, verdict, suitable for, ingredients table, metrics table,
    pros/cons, community score, sources.
    """
    # 1. PRODUCT HEADER PANEL
    header_line1 = f"{report.product_name}                (Score: {report.overall_score}/10)"
    header_line2 = f"{report.price_range} · {report.review_count}"
    sentiment_badge = f"[{_sentiment_style(report.sentiment)}]{report.sentiment.upper()}[/]"
    derm_badge = " [bold cyan]Derm Recommended ✦[/]" if report.dermatologist_recommended else ""
    header_line3 = f"{sentiment_badge}  {derm_badge}"

    header_content = f"{header_line1}\n{header_line2}\n{header_line3}"
    console.print(
        Panel(
            header_content,
            title=f"[bold]{report.brand}[/] · [dim]{report.subcategory}[/]",
            border_style="cyan",
            box=box.ROUNDED,
        )
    )

    # 2. AI VERDICT
    console.print(Panel(report.verdict, title="[bold]AI Verdict[/]", border_style="dim", box=box.ROUNDED))
    console.print()

    # 3. SUITABLE FOR
    suitable = ", ".join(report.suitable_skin_types) if report.suitable_skin_types else "-"
    console.print("[bold]Suitable for:[/]", suitable)
    console.print()

    # 4. KEY INGREDIENTS TABLE
    ing_table = Table(title="Key Ingredients", box=box.ROUNDED, border_style="dim")
    ing_table.add_column("Ingredient", style="cyan")
    ing_table.add_column("Star Active", justify="center")
    star_set = set(report.star_ingredients or [])
    for ing in report.key_ingredients or []:
        ing_table.add_row(ing, "*" if ing in star_set else "-")
    if not (report.key_ingredients):
        ing_table.add_row("-", "-")
    console.print(ing_table)
    console.print()

    # 5. PERFORMANCE METRICS (progress bars)
    m = report.metrics
    metrics_table = Table(title="Performance Metrics", box=box.ROUNDED, border_style="dim")
    metrics_table.add_column("Metric", style="cyan")
    metrics_table.add_column("Score", justify="right", width=6)
    metrics_table.add_column("Bar", style="green")
    for label, val in [
        ("Ingredient Quality", m.ingredient_quality),
        ("Efficacy", m.efficacy),
        ("Skin Compatibility", m.skin_compatibility),
        ("Texture & Scent", m.texture_scent),
        ("Packaging", m.packaging),
        ("Value for Money", m.value_for_money),
    ]:
        metrics_table.add_row(label, f"{val:.1f}", _score_bar(val))
    console.print(metrics_table)
    console.print()

    # 6. PROS & CONS (two-column)
    pros_text = "\n".join(f"• {p}" for p in (report.pros or ["-"])[:5])
    cons_text = "\n".join(f"• {c}" for c in (report.cons or ["-"])[:4])
    pros_panel = Panel(pros_text, title="[bold green]✦ STRENGTHS[/]", border_style="green", box=box.ROUNDED)
    cons_panel = Panel(cons_text, title="[bold red]◆ WEAKNESSES[/]", border_style="red", box=box.ROUNDED)
    console.print(Columns([pros_panel, cons_panel], equal=True, expand=True))
    console.print()

    # 7. COMMUNITY LOVE SCORE
    social = report.social_score
    bar = _score_bar(social / 100.0 * 10, width=10)  # 0–100 -> 0–10 scale for bar
    console.print(
        f"[bold]Social Score:[/] [cyan]{social}/100[/]  [green]{bar}[/]  [dim]Community sentiment index[/]"
    )
    console.print()

    # 8. SOURCES
    console.print("[bold]Sources[/]")
    for i, src in enumerate(report.sources or [], 1):
        console.print(f"  [bold][{i}][/] {src.title}")
        console.print(f"      [dim]{src.snippet}[/]")
        console.print(f"      [link={src.url}]{src.url}[/]")
        console.print()
