# Crazytel MCP Server

An MCP server for the [Crazytel](https://crazytel.com.au) API. It is built with FastMCP and runs on Prefect Horizon.

The tools come from Crazytel's official OpenAPI spec ([`crazytel_openapi.json`](crazytel_openapi.json), downloaded from `https://crazytel.io/openapi.json`). The server exposes 90 tools in two groups:

- **Core account:** balance, phone numbers (search, purchase, configure, delete), SIP trunks, verified caller IDs, IPND addresses and account holders, and customer CDRs.
- **SMS Center:** send, bulk-send and schedule SMS, plus conversations, messages and delivery events, contacts and contact lists, opt-out lists, quick templates, spam and inbound-block rules, and usage stats.

Some endpoints are left out on purpose:

- Deprecated endpoints (v1 SMS send, v1 CDRs).
- Webhook-secret endpoints.
- CSV import and export endpoints.
- Product groups outside this scope: CrazyAI Voice, AI Bridge, Smart Routes, Fax, CrazyPIN and call recordings.

Every non-GET tool is marked `destructive_hint=True`. MCP clients use this flag to ask the user before sending SMS, spending credit, or changing or deleting data.

## Configuration

| Env var | Required | Notes |
|---|---|---|
| `CRAZYTEL_API_KEY` | yes | Starts with `CT-Key-`. Get it from the Crazytel portal, under API Management. |
| `CRAZYTEL_BASE_URL` | no | Defaults to `https://api.crazytel.io`. |

Crazytel limits the API to **60 requests per minute**. Your API key may also have an IP ACL. If it does, allow the IPs that Horizon sends requests from, or turn off the ACL for this key.

## Run locally

```bash
uv venv && uv pip install -e .
CRAZYTEL_API_KEY=CT-Key-... uv run fastmcp run server.py:mcp
```

## Deploy on Prefect Horizon

1. Go to [horizon.prefect.io](https://horizon.prefect.io) and connect this GitHub repo.
2. Set the **entrypoint** to `server.py:mcp`.
3. Add the **environment variable** `CRAZYTEL_API_KEY` as a secret.
4. Deploy. The server is served at `https://<name>.fastmcp.app/mcp`.
5. Keep Horizon's access control on. Anyone who can reach this server can send SMS and buy numbers on the account.

## Before making this repo public

The repo's free GitHub plan does not allow branch protection on private repos. When the repo goes public, do these steps first:

1. Turn on branch protection for `main`. Require a pull request with 1 approval, dismiss stale reviews, and block force pushes and deletions. Horizon deploys from `main` with the API key loaded, so only reviewed code should reach it.
2. Run a secret scan over the full history: `gitleaks git . --no-banner`.
3. Check that Horizon access control is on for the deployed server.

## Updating the API spec

```bash
curl -sSL https://crazytel.io/openapi.json -o crazytel_openapi.json
uv run fastmcp inspect server.py:mcp
```

Check the tool count and names in the inspect output before you commit.
