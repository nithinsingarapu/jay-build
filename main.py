"""
Entry point for the Product Review Agent.
REPL loop: prompt for product name, run search -> analyze -> render.
"""

from rich.console import Console
from rich.panel import Panel
from rich import box

from config import DEBUG_LOG
from agent.analyzer import analyze_product
from agent.renderer import render_report
from agent.searcher import search_and_fetch

console = Console()


def _show_header() -> None:
    """Print branded header and subtitle."""
    console.print()
    console.print(
        Panel(
            "[bold cyan]Jay[/] - [dim]product intelligence agent[/]",
            subtitle="[dim]Enter a product name (or 'quit' to exit)[/]",
            border_style="cyan",
            box=box.ROUNDED,
        )
    )
    console.print()


def main() -> None:
    """REPL: show header once, then loop prompt -> pipeline -> render."""
    _show_header()

    while True:
        try:
            product = console.input("[bold]Enter a product name (or 'quit' to exit):[/] ").strip()
        except (EOFError, KeyboardInterrupt):
            console.print("\n[dim]Goodbye.[/]")
            break
        if not product:
            continue
        if product.lower() == "quit":
            console.print("[dim]Goodbye.[/]")
            break

        try:
            console.print("[bold]Step 1/3:[/] Search (ddgs + fetch pages)")
            bundle = search_and_fetch(product)
            console.print("[bold]Step 2/3:[/] Analyze (Groq + parse)")
            report = analyze_product(product, bundle)
            console.print("[bold]Step 3/3:[/] Render report")
            if "could not be completed" in (report.verdict or ""):
                console.print("[dim]Analysis failed; see debug.log for details.[/]")
                if DEBUG_LOG.exists():
                    try:
                        tail = DEBUG_LOG.read_text(encoding="utf-8")[-500:]
                        if "429" in tail or "quota" in tail.lower():
                            console.print("[yellow]Likely cause: API rate limit / quota. Try again in a few minutes.[/]")
                    except Exception:
                        pass
                console.print()
            render_report(report)
        except Exception as e:
            console.print(f"[red]Error:[/] {e}")
        console.print()


if __name__ == "__main__":
    main()
