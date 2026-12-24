"""Get one record for each input item."""
import gc
import json
from urllib.parse import quote

from wormation_plugin_sdk import forms
from wormation_plugin_sdk.v3.guest import Err, host, node, types

# A collection reads a clock that the build stubs out, which crashes the node.
# Every execution starts a fresh instance, so no memory leaks between runs.
gc.disable()

KIND = "acme.records"
BASE_URL = "https://api.acme.example/v1/records/"

# Build the schema once at module scope to save fuel.
CONFIG_SCHEMA = json.dumps(forms.schema({"fields": [
    # templates() lets users enter {{ $json.id }}; render() evaluates it per item.
    forms.templates(forms.identifier("recordId", "Record ID", required=True, placeholder="{{ $json.id }}")),
    forms.toggle("useRawData", "Raw data (full response)", default=False, runtimeExpression=False),
]}))


class ItemFailed(Exception):
    """One item failed. The others can continue if the user allows it."""


def read_config(text):
    raw = json.loads(text).get("useRawData", False)
    if not isinstance(raw, bool):
        raise Err(types.NodeError_Config("useRawData must be a boolean"))
    return raw


def render(field, origin):
    try:
        return json.loads(host.render(field, origin))
    except Err as error:
        raise ItemFailed(f"{field}: {error.value}") from None


def send(method, url, payload=None):
    headers = [("accept", "application/json")]
    if payload is not None:
        headers.append(("content-type", "application/json"))
    try:
        # The host adds the credential. Never send an authorization header.
        response = host.http_fetch(host.HttpRequest(
            method=method, url=url, headers=headers,
            body=None if payload is None else json.dumps(payload).encode(),
            max_response_bytes=2 * 1024 * 1024, timeout_ms=10_000,
        ))
    except Err as error:
        # The host refused or lost the request. The outcome of a write is unknown.
        raise ItemFailed(f"request failed: {error.value}") from None
    # Name the status only. Response bodies can contain private data.
    if not 200 <= response.status < 300:
        raise ItemFailed(f"the API returned HTTP {response.status}")
    try:
        return response, json.loads(response.body) if response.body else None
    except ValueError:
        raise ItemFailed("the API returned invalid JSON") from None


def to_items(response, body, use_raw_data):
    if use_raw_data:
        return [{"status": response.status, "headers": dict(response.headers), "body": body}]
    if body is None:
        return [{}]
    return [row if isinstance(row, dict) else {"value": row} for row in (body if isinstance(body, list) else [body])]


def run_item(origin, use_raw_data):
    value = render("recordId", origin)
    record_id = "" if value is None else str(value).strip()
    if record_id in ("", ".", ".."):
        raise ItemFailed("recordId is empty or invalid")
    return to_items(*send("GET", BASE_URL + quote(record_id, safe="")), use_raw_data)


@node.guest
class Records:
    def descriptors(self):
        return [types.Descriptor(
            kind=KIND,
            display_name="Acme Records",
            category="Integrations",
            description="Gets one record for each input item.",
            icon="globe",
            inputs=["main"],
            outputs=["main"],
            dynamic_outputs=False,
            config_schema=CONFIG_SCHEMA,
            automatic_retry=True,  # Use False in a kind that writes.
            requires=[types.Capability.BATCH, types.Capability.EXPRESSIONS, types.Capability.HTTP],
        )]

    def output_ports(self, kind, config):
        return ["main"]

    def execute(self, kind, context):
        if kind != KIND:
            raise Err(types.NodeError_Config("unknown node kind"))
        use_raw_data = read_config(context.config)
        # The host passes windows of up to 15 items; origins count over the whole input.
        items = json.loads(next((port.items for port in context.inputs if port.port == "main"), "[]"))
        offset = context.batch.offset if context.batch else 0
        outcomes = []
        for index in range(len(items)):
            origin = types.Source("main", offset + index)
            try:
                rows = run_item(origin, use_raw_data)
            except ItemFailed as error:
                if not context.collect_item_errors:
                    raise Err(types.NodeError_Execution(str(error))) from None
                outcomes.append(types.Outcome_Failure(types.ItemError(origin, str(error))))
                continue
            outcomes += [types.Outcome_Item(types.OutputItem("main", json.dumps(row), origin)) for row in rows]
        return types.NodeResult_Output(outcomes)
