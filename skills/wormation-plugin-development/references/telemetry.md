# Plugin telemetry

Trace a plugin's work with spans. Requires Wormation 0.23 or later. The Rust
helpers need SDK 0.1.1 or later.

## Annotate the guest

The worker creates `plugin.operation` and HTTP client spans for existing guests.
Use a static `operation` select for meaningful labels. Never put URLs, IDs,
payloads, credentials or raw errors into telemetry. Keep exporters and trace
headers in the host; a guest needs no collector grant.

With Rust SDK 0.1.1 or later and the `guest` feature, call `guest::telemetry::fallback()` when
switching lookup strategies. Use `batch()` or `once()` for execution mode.
Keep `let _item = guest::telemetry::item();` in the loop body and scope
`let _phase = guest::telemetry::phase(guest::telemetry::Phase::Transform);`
inside the work being timed. Allow one item and one phase at a time; the
host accepts 64 events per execution, including closing events.

## Read traces locally

For an existing local observability setup, look for `wormation-worker` in
Jaeger at `http://localhost:16686`. The `observability` Compose profile uses
the OTLP endpoint `http://localhost:4317`. Item spans depend on the worker's
`WORMATION_PLUGIN_ITEM_SPANS` setting. Trace propagation is limited to
approved exact origins in `WORMATION_TRACE_ORIGINS`.

[Observe a plugin](https://docs.wormation.com/wormation/latest/marketplace/plugins.html#_observe_a_plugin)
