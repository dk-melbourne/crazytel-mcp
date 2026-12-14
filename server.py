"""Crazytel MCP server (Core account + SMS Center), generated from Crazytel's official OpenAPI spec.

Run locally:   CRAZYTEL_API_KEY=... fastmcp run server.py:mcp
Prefect Horizon entrypoint: server.py:mcp
"""

import json
import os
import re
from pathlib import Path

import httpx2
from fastmcp import FastMCP
from fastmcp.server.providers.openapi import MCPType
from mcp.types import ToolAnnotations

SPEC_PATH = Path(__file__).parent / "crazytel_openapi.json"
BASE_URL = os.environ.get("CRAZYTEL_BASE_URL", "https://api.crazytel.io")

# Tag groups from the Crazytel spec that this server exposes.
CORE_TAGS = {
    "Balance",
    "Phone Numbers",
    "Verified Caller IDs",
    "Customer CDRs",
    "SIP Trunks",
    "Account Addresses",
    "Account Holders",
}
SMS_CENTER_PREFIX = "SMS Center"

# Excluded inside the chosen groups: secret handling and file upload/download routes.
EXCLUDED_PATHS = re.compile(r"status_callback_secret|\.csv$|/import(-csv)?$")


def _load_spec() -> dict:
    spec = json.loads(SPEC_PATH.read_text())
    # Drop deprecated operations (v1 SMS send, v1 CDRs) before FastMCP parses the spec.
    for ops in spec["paths"].values():
        for method in [m for m, op in ops.items() if isinstance(op, dict) and op.get("deprecated")]:
            del ops[method]
    return spec


def _in_scope(route, _route_type):
    tag = route.tags[0] if route.tags else ""
    if (tag in CORE_TAGS or tag.startswith(SMS_CENTER_PREFIX)) and not EXCLUDED_PATHS.search(route.path):
        return MCPType.TOOL
    return MCPType.EXCLUDE


def _tool_names(spec: dict) -> dict[str, str]:
    """Readable tool names from each operation's summary, e.g. 'Send one SMS now' -> send_one_sms_now."""
    names: dict[str, str] = {}
    for ops in spec["paths"].values():
        for op in ops.values():
            if isinstance(op, dict) and op.get("operationId") and op.get("summary"):
                summary = op["summary"].split("(")[0]
                name = re.sub(r"[^a-z0-9]+", "_", summary.lower()).strip("_")[:60]
                names[op["operationId"]] = NAME_OVERRIDES.get(name, name)
    return names


NAME_OVERRIDES = {
    "send_one_sms_now": "send_sms",
    "send_one_sms_body_to_up_to_50_000_recipients": "send_bulk_sms",
    "schedule_a_single_or_bulk_sms": "schedule_sms",
    "purchase_did_phone_number": "purchase_did",
    "list_available_dids_phone_numbers": "list_available_numbers",
    "get_addresses": "get_did_addresses",
    "get_owners": "get_did_owners",
    "get_cities": "get_did_cities",
    "get_destinations": "get_did_destinations",
}


def _annotate(route, component):
    read_only = route.method == "GET"
    component.annotations = ToolAnnotations(
        title=route.summary,
        read_only_hint=read_only,
        destructive_hint=not read_only,
        idempotent_hint=route.method in ("GET", "PUT", "DELETE"),
        open_world_hint=True,
    )


def _client() -> httpx2.AsyncClient:
    api_key = os.environ.get("CRAZYTEL_API_KEY", "").strip()  # pasted keys often carry a trailing newline
    return httpx2.AsyncClient(
        base_url=BASE_URL,
        headers={"x-crazytel-api-key": api_key},
        timeout=30.0,
    )


spec = _load_spec()
mcp = FastMCP.from_openapi(
    openapi_spec=spec,
    client=_client(),
    name="Crazytel",
    route_map_fn=_in_scope,
    mcp_component_fn=_annotate,
    mcp_names=_tool_names(spec),
    # Live responses carry fields the spec doesn't declare (e.g. account_code), so strict
    # output-schema validation rejects valid data.
    validate_output=False,
    instructions=(
        "Crazytel (Australian VoIP/SMS carrier) account tools: balance, phone numbers (DIDs), "
        "SIP trunks, verified caller IDs, CDRs, and SMS Center (send/schedule/bulk SMS, "
        "conversations, contacts, contact lists, opt-outs, templates, stats). "
        "Phone numbers use E.164 without '+', e.g. 61412345678. Tools marked destructive send "
        "messages, spend account credit, or change/delete data - confirm with the user first. "
        "SMS message-history tools default to the last 30 days; pass from/to for older messages. "
        "API rate limit is 60 requests/minute."
    ),
)

if __name__ == "__main__":
    mcp.run()
