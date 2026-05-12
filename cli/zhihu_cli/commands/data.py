"""Typer CLI commands for Data API (Bearer + Timestamp auth)."""

from typing import Optional

import typer

from zhihu_cli.clients.data import DataClient
from zhihu_cli.config import Settings
from zhihu_cli.models.data import ChatMessageRequest
from zhihu_cli.utils.output import console, print_json, print_table, print_stream_chunk

app = typer.Typer(help="Zhihu Data API (Bearer + Timestamp auth)")


def _get_client() -> DataClient:
    settings = Settings()
    return DataClient(bearer_token=settings.zhihu_bear_token)


@app.command("hot-list")
def hot_list(
    limit: int = typer.Option(30, "--limit", "-l", help="Number of results (max 30)"),
    format: str = typer.Option("json", "--format", "-f", help="Output format: json, table"),
):
    """Get current Zhihu hot list."""
    with _get_client() as client:
        result = client.hot_list(limit=limit)

    if format == "table":
        if result.Data and result.Data.Items:
            rows = [
                {
                    "#": i + 1,
                    "Title": item.Title[:50] + "..." if len(item.Title) > 50 else item.Title,
                    "Summary": (item.Summary or "")[:60] + "..." if len(item.Summary or "") > 60 else (item.Summary or ""),
                }
                for i, item in enumerate(result.Data.Items)
            ]
            print_table(rows, title=f"Zhihu Hot List ({result.Data.Total} items)")
        else:
            console.print("[dim]No hot items found[/dim]")
    else:
        print_json(result.model_dump())


@app.command("global-search")
def global_search(
    query: str = typer.Option(..., "--query", "-q", help="Search query"),
    count: int = typer.Option(10, "--count", "-c", help="Number of results (max 20)"),
    format: str = typer.Option("json", "--format", "-f", help="Output format: json, table"),
):
    """Search all Zhihu content (answers, articles, etc.)."""
    with _get_client() as client:
        result = client.global_search(query, count=count)

    if format == "table":
        if result.Data and result.Data.Items:
            rows = [
                {
                    "#": i + 1,
                    "Title": item.Title[:40] + "..." if len(item.Title) > 40 else item.Title,
                    "Type": item.ContentType,
                    "Author": item.AuthorName,
                    "Votes": item.VoteUpCount,
                }
                for i, item in enumerate(result.Data.Items)
            ]
            print_table(rows, title=f"Global Search: {query}")
        else:
            console.print("[dim]No results found[/dim]")
    else:
        print_json(result.model_dump())


@app.command("zhihu-search")
def zhihu_search(
    query: str = typer.Option(..., "--query", "-q", help="Search query"),
    count: int = typer.Option(10, "--count", "-c", help="Number of results (max 10)"),
    format: str = typer.Option("json", "--format", "-f", help="Output format: json, table"),
):
    """Search Zhihu content only."""
    with _get_client() as client:
        result = client.zhihu_search(query, count=count)

    if format == "table":
        if result.Data and result.Data.Items:
            rows = [
                {
                    "#": i + 1,
                    "Title": item.Title[:40] + "..." if len(item.Title) > 40 else item.Title,
                    "Type": item.ContentType,
                    "Author": item.AuthorName,
                    "Score": item.RankingScore if hasattr(item, 'RankingScore') else "N/A",
                }
                for i, item in enumerate(result.Data.Items)
            ]
            print_table(rows, title=f"Zhihu Search: {query}")
        else:
            console.print("[dim]No results found[/dim]")
    else:
        print_json(result.model_dump())


@app.command("chat")
def chat(
    model: str = typer.Option(..., "--model", "-m", help="Model: zhida-fast-1p5, zhida-thinking-1p5, zhida-agent"),
    message: str = typer.Option(..., "--message", "-p", help="User message/prompt"),
    stream: bool = typer.Option(False, "--stream/--no-stream", help="Enable SSE streaming"),
    system: Optional[str] = typer.Option(None, "--system", "-s", help="System prompt (optional)"),
    format: str = typer.Option("json", "--format", "-f", help="Output format: json (ignored for streaming)"),
):
    """Chat with Zhihu Zhida AI models."""
    messages = []
    if system:
        messages.append(ChatMessageRequest(role="system", content=system))
    messages.append(ChatMessageRequest(role="user", content=message))

    with _get_client() as client:
        if stream:
            console.print("[dim]Streaming response...[/dim]\n")
            try:
                for chunk in client.chat_stream(model=model, messages=messages):
                    print_stream_chunk(chunk, show_reasoning=True)
                console.print()  # final newline
            except KeyboardInterrupt:
                console.print("\n[yellow]Stream interrupted.[/yellow]")
        else:
            result = client.chat(model=model, messages=messages)
            if format == "table":
                for choice in result.choices:
                    if choice.message:
                        if choice.message.reasoning_content:
                            console.print(f"[dim]{choice.message.reasoning_content}[/dim]\n")
                        console.print(choice.message.content or "")
            else:
                print_json(result.model_dump())
