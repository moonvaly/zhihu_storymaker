"""Typer CLI commands for OAuth API (OAuth 2.0 Bearer token)."""

import typer

from zhihu_cli.clients.oauth import OAuthClient
from zhihu_cli.utils.output import print_json, print_table

app = typer.Typer(help="Zhihu OAuth 2.0 API")


@app.command("get-token")
def get_access_token(
    app_id: str = typer.Option(..., "--app-id", help="Third-party App ID"),
    app_key: str = typer.Option(..., "--app-key", help="Third-party App Key"),
    code: str = typer.Option(..., "--code", "-c", help="Authorization code from OAuth flow"),
    redirect_uri: str = typer.Option("", "--redirect-uri", "-r", help="Redirect URI registered with the app"),
    grant_type: str = typer.Option("authorization_code", "--grant-type", "-g", help="Grant type"),
    format: str = typer.Option("json", "--format", "-f", help="Output format: json, table"),
):
    """Exchange authorization_code for an access_token."""
    with OAuthClient() as client:
        result = client.get_access_token(
            app_id=app_id,
            app_key=app_key,
            code=code,
            grant_type=grant_type,
            redirect_uri=redirect_uri,
        )

    if format == "table":
        rows = [
            {"Field": "access_token", "Value": result.access_token},
            {"Field": "token_type", "Value": result.token_type},
            {"Field": "expires_in", "Value": str(result.expires_in)},
        ]
        print_table(rows, title="Access Token")
    else:
        print_json(result.model_dump())


@app.command("user-info")
def user_info(
    access_token: str = typer.Option(..., "--access-token", "-t", help="OAuth access token"),
    format: str = typer.Option("json", "--format", "-f", help="Output format: json, table"),
):
    """Get current authorized user profile."""
    with OAuthClient() as client:
        result = client.get_user_info(access_token)

    if format == "table":
        rows = [
            {"Field": k, "Value": str(v)}
            for k, v in result.model_dump().items()
        ]
        print_table(rows, title="User Info")
    else:
        print_json(result.model_dump())


@app.command("followers")
def followers(
    access_token: str = typer.Option(..., "--access-token", "-t", help="OAuth access token"),
    page: int = typer.Option(0, "--page", "-p", help="Page number (0-based)"),
    per_page: int = typer.Option(10, "--per-page", "-n", help="Items per page"),
    format: str = typer.Option("json", "--format", "-f", help="Output format: json, table"),
):
    """Get current user's followers list."""
    with OAuthClient() as client:
        result = client.get_followers(access_token, page=page, per_page=per_page)

    if format == "table":
        rows = [
            {
                "uid": str(u.uid),
                "fullname": u.fullname,
                "headline": u.headline[:50] + "..." if len(u.headline) > 50 else u.headline,
                "gender": u.gender,
            }
            for u in result
        ]
        print_table(rows, title=f"Followers (page {page})")
    else:
        print_json([u.model_dump() for u in result])
