"""Typer CLI commands for Community API (HMAC-SHA256 auth)."""

from typing import Optional

import typer

from zhihu_cli.clients.community import CommunityClient
from zhihu_cli.config import Settings
from zhihu_cli.utils.output import console, print_json, print_table

app = typer.Typer(help="Zhihu Community API (HMAC-SHA256 auth)")


def _get_client() -> CommunityClient:
    settings = Settings()
    return CommunityClient(app_key=settings.app_key, app_secret=settings.app_secret)


@app.command("ring-detail")
def ring_detail(
    ring_id: str = typer.Option(..., "--ring-id", "-r", help="Community ring ID"),
    page_size: int = typer.Option(20, "--page-size", "-s", help="Items per page (max 50)"),
    page_num: int = typer.Option(1, "--page-num", "-p", help="Page number"),
    format: str = typer.Option("json", "--format", "-f", help="Output format: json, table"),
):
    """Get community ring details and latest contents."""
    with _get_client() as client:
        result = client.ring_detail(ring_id, page_size=page_size, page_num=page_num)

    if format == "table":
        ring = result.data.ring_info
        console.print(f"\n[bold]{ring.ring_name}[/bold] — {ring.ring_desc}")
        console.print(f"Members: {ring.membership_num} | Discussions: {ring.discussion_num}\n")
        if result.data.contents:
            rows = [
                {
                    "pin_id": c.pin_id,
                    "title": c.title or "(no title)",
                    "author": c.author_name,
                    "likes": c.like_num,
                    "comments": c.comment_num,
                }
                for c in result.data.contents
            ]
            print_table(rows, title="Latest Contents")
        else:
            console.print("[dim]No contents[/dim]")
    else:
        print_json(result.model_dump())


@app.command("story-list")
def story_list(
    format: str = typer.Option("json", "--format", "-f", help="Output format: json, table"),
):
    """List all hackathon stories (2026 Hackathon)."""
    with _get_client() as client:
        result = client.story_list()

    if format == "table":
        if result.data:
            rows = [
                {
                    "work_id": s.work_id,
                    "title": s.title,
                    "labels": ", ".join(s.labels),
                    "description": s.description[:60] + "..." if len(s.description) > 60 else s.description,
                }
                for s in result.data
            ]
            print_table(rows, title="Hackathon Stories")
        else:
            console.print("[dim]No stories found[/dim]")
    else:
        print_json(result.model_dump())


@app.command("story-detail")
def story_detail(
    work_id: int = typer.Option(..., "--work-id", "-w", help="Story work ID"),
    format: str = typer.Option("json", "--format", "-f", help="Output format: json, table"),
):
    """Get hackathon story chapter detail by work_id."""
    with _get_client() as client:
        result = client.story_detail(work_id)

    if format == "table":
        if result.data:
            story = result.data
            console.print(f"\n[bold]{story.chapter_name}[/bold] by {story.author_name}")
            console.print(f"Labels: {', '.join(story.labels)}")
            if story.introduction:
                console.print(f"\n[italic]{story.introduction}[/italic]")
            console.print(f"\n{story.content[:500]}{'...' if len(story.content) > 500 else ''}")
        else:
            console.print("[dim]Story not found[/dim]")
    else:
        print_json(result.model_dump())


@app.command("publish")
def publish(
    ring_id: str = typer.Option(..., "--ring-id", "-r", help="Target community ring ID"),
    content: str = typer.Option(..., "--content", "-c", help="Content body text"),
    title: Optional[str] = typer.Option(None, "--title", "-t", help="Content title (optional)"),
    image_urls: Optional[list[str]] = typer.Option(None, "--image-urls", "-i", help="Image URLs (optional, space-separated)"),
    format: str = typer.Option("json", "--format", "-f", help="Output format: json, table"),
):
    """Publish a thought/pin to a community ring. Rate limit: 5/hour."""
    with _get_client() as client:
        result = client.publish_pin(
            ring_id=ring_id,
            content=content,
            title=title or "",
            image_urls=image_urls,
        )

    if format == "table":
        if result.data:
            console.print(f"[green]Published![/green] content_token: {result.data.content_token}")
    else:
        print_json(result.model_dump())
