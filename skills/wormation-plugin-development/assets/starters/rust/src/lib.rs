//! Get one record for each input item.
use serde_json::{Map, Value, json};
use wormation_plugin_sdk::forms::{Field, schema};
use wormation_plugin_sdk::guest_v3::{
    self, Capability, Context, Descriptor, NodeError, NodeResult, Outcome, OutputItem, Source,
    exports::wormation::node::node::Guest,
    host::{self, HttpRequest, HttpResponse},
    wormation::node::types::ItemError,
};

const KIND: &str = "acme.records";
const BASE_URL: &str = "https://api.acme.example/v1/records/";

struct Records;

fn config_schema() -> String {
    schema(json!({ "fields": [
        // templates() lets users enter {{ $json.id }}; render() evaluates it per item.
        Field::identifier("recordId", "Record ID").required(true).placeholder("{{ $json.id }}").templates().render(),
        Field::switch("useRawData", "Raw data (full response)").default_value(false).runtime_expression(false).render(),
    ]}))
    .expect("valid form")
    .to_string()
}

fn read_config(text: &str) -> Result<bool, NodeError> {
    let config: Value = serde_json::from_str(text).map_err(|e| NodeError::Config(e.to_string()))?;
    match config.get("useRawData") {
        None => Ok(false),
        Some(Value::Bool(raw)) => Ok(*raw),
        _ => Err(NodeError::Config("useRawData must be a boolean".into())),
    }
}

fn render(field: &str, origin: &Source) -> Result<Value, String> {
    let text = host::render(field, origin).map_err(|e| format!("{field}: {e}"))?;
    serde_json::from_str(&text).map_err(|e| format!("{field}: {e}"))
}

fn send(method: &str, url: String, payload: Option<&Value>) -> Result<(HttpResponse, Value), String> {
    let mut headers = vec![("accept".to_owned(), "application/json".to_owned())];
    if payload.is_some() {
        headers.push(("content-type".into(), "application/json".into()));
    }
    // The host adds the credential. Never send an authorization header.
    let response = host::http_fetch(&HttpRequest {
        method: method.into(),
        url,
        headers,
        body: payload.map(|value| value.to_string().into_bytes()),
        max_response_bytes: 2 * 1024 * 1024,
        timeout_ms: 10_000,
    })
    // The host refused or lost the request. The outcome of a write is unknown.
    .map_err(|e| format!("request failed: {e}"))?;
    // Name the status only. Response bodies can contain private data.
    if !(200..300).contains(&response.status) {
        return Err(format!("the API returned HTTP {}", response.status));
    }
    let body = if response.body.is_empty() {
        Value::Null
    } else {
        serde_json::from_slice(&response.body).map_err(|_| "the API returned invalid JSON")?
    };
    Ok((response, body))
}

fn to_items((response, body): (HttpResponse, Value), raw: bool) -> Vec<Value> {
    if raw {
        let headers: Map<_, _> = response.headers.into_iter().map(|(k, v)| (k, v.into())).collect();
        return vec![json!({ "status": response.status, "headers": headers, "body": body })];
    }
    let rows = match body {
        Value::Null => return vec![json!({})],
        Value::Array(rows) => rows,
        row => vec![row],
    };
    rows.into_iter().map(|row| if row.is_object() { row } else { json!({ "value": row }) }).collect()
}

/// Encode a value as exactly one URL path segment.
fn segment(text: &str) -> String {
    text.bytes()
        .map(|b| match b {
            b'A'..=b'Z' | b'a'..=b'z' | b'0'..=b'9' | b'-' | b'.' | b'_' | b'~' => char::from(b).to_string(),
            _ => format!("%{b:02X}"),
        })
        .collect()
}

fn run_item(origin: &Source, raw: bool) -> Result<Vec<Value>, String> {
    let id = match render("recordId", origin)? {
        Value::String(id) => id.trim().to_owned(),
        Value::Number(id) => id.to_string(),
        _ => String::new(),
    };
    if matches!(id.as_str(), "" | "." | "..") {
        return Err("recordId is empty or invalid".into());
    }
    Ok(to_items(send("GET", format!("{BASE_URL}{}", segment(&id)), None)?, raw))
}

impl Guest for Records {
    fn descriptors() -> Vec<Descriptor> {
        vec![Descriptor {
            kind: KIND.into(),
            display_name: "Acme Records".into(),
            category: "Integrations".into(),
            description: "Gets one record for each input item.".into(),
            icon: "globe".into(),
            inputs: vec!["main".into()],
            outputs: vec!["main".into()],
            dynamic_outputs: false,
            config_schema: config_schema(),
            automatic_retry: true, // Use false in a kind that writes.
            requires: vec![Capability::Batch, Capability::Expressions, Capability::Http],
        }]
    }

    fn output_ports(_kind: String, _config: String) -> Vec<String> {
        vec!["main".into()]
    }

    fn execute(kind: String, context: Context) -> Result<NodeResult, NodeError> {
        if kind != KIND {
            return Err(NodeError::Config("unknown node kind".into()));
        }
        let raw = read_config(&context.config)?;
        // The host passes windows of up to 15 items; origins count over the whole input.
        let items: Vec<Value> = match context.inputs.iter().find(|input| input.port == "main") {
            Some(input) => serde_json::from_str(&input.items).map_err(|e| NodeError::Execution(e.to_string()))?,
            None => Vec::new(),
        };
        let offset = context.batch.as_ref().map_or(0, |batch| batch.offset);
        let mut outcomes = Vec::new();
        for index in 0..items.len() as u32 {
            let origin = Source { port: "main".into(), index: offset + index };
            match run_item(&origin, raw) {
                Ok(rows) => outcomes.extend(rows.into_iter().map(|row| {
                    Outcome::Item(OutputItem { port: "main".into(), item: row.to_string(), origin: Some(origin.clone()) })
                })),
                Err(message) if context.collect_item_errors => {
                    outcomes.push(Outcome::Failure(ItemError { origin, message }));
                }
                Err(message) => return Err(NodeError::Execution(message)),
            }
        }
        Ok(NodeResult::Output(outcomes))
    }
}

guest_v3::export_v3!(Records with_types_in guest_v3);
