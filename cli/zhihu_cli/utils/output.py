"""Rich-based output formatting helpers for CLI commands."""

import json as _json

from rich.console import Console
from rich.table import Table
from rich.json import JSON

console = Console()


def print_json(data):
    """Pretty-print data as formatted JSON using Rich."""
    json_str = _json.dumps(data, ensure_ascii=False, indent=2, default=str)
    console.print(JSON(json_str))


def print_table(rows: list[dict], title: str | None = None):
    """Print a list of dicts as a Rich table.

    Column headers are inferred from the keys of the first row.
    """
    if not rows:
        console.print("[dim](empty)[/dim]")
        return

    table = Table(title=title, show_header=True, header_style="bold cyan")
    for key in rows[0].keys():
        table.add_column(key, overflow="fold")

    for row in rows:
        table.add_row(*[str(v) for v in row.values()])

    console.print(table)


def print_stream_chunk(chunk, show_reasoning: bool = True):
    """Print a single streaming chat chunk incrementally.

    For reasoning content: dim style. For answer content: normal style.
    """
    for choice in chunk.choices:
        if choice.delta:
            if show_reasoning and choice.delta.reasoning_content:
                console.print(choice.delta.reasoning_content, end="", style="dim")
            if choice.delta.content:
                console.print(choice.delta.content, end="")
    # Flush if there's no newline at end
    # (Don't add extra newlines during streaming)
