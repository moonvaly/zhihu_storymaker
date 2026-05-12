"""Zhihu CLI — unified command-line interface for Zhihu Open APIs.

Three subcommand groups:
  zhihu-cli community  — Community API (HMAC-SHA256 auth)
  zhihu-cli data       — Data API (Bearer + Timestamp auth)
  zhihu-cli oauth      — OAuth 2.0 API (Bearer token)

Usage:
  zhihu-cli --help
  zhihu-cli community --help
  zhihu-cli data --help
  zhihu-cli oauth --help
"""

import typer

from zhihu_cli.commands import community, data, oauth

app = typer.Typer(
    name="zhihu-cli",
    help="Zhihu Open API CLI — access Community, Data, and OAuth APIs",
    no_args_is_help=True,
)

app.add_typer(community.app, name="community")
app.add_typer(data.app, name="data")
app.add_typer(oauth.app, name="oauth")


if __name__ == "__main__":
    app()
