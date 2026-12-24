import { httpFetch, render } from "@wormation/plugin-sdk/v3";
import { identifier, schema, templates, toggle } from "@wormation/plugin-sdk/forms";

const KIND = "acme.records";
const BASE_URL = "https://api.acme.example/v1/records/";

// Build the schema once at module scope to save fuel.
const configSchema = JSON.stringify(schema({
  fields: [
    // templates() lets users enter {{ $json.id }}; render() evaluates it per item.
    templates(identifier("recordId", "Record ID", { required: true, placeholder: "{{ $json.id }}" })),
    toggle("useRawData", "Raw data (full response)", { default: false, runtimeExpression: false }),
  ],
}));

const descriptors = () => [{
  kind: KIND,
  displayName: "Acme Records",
  category: "Integrations",
  description: "Gets one record for each input item.",
  icon: "globe",
  inputs: ["main"],
  outputs: ["main"],
  dynamicOutputs: false,
  configSchema,
  automaticRetry: true, // Use false in a kind that writes.
  requires: ["batch", "expressions", "http"],
}];

const configError = val => ({ tag: "config", val });
const executionError = val => ({ tag: "execution", val });
const isObject = value => value !== null && typeof value === "object" && !Array.isArray(value);

function readConfig(text) {
  const { useRawData = false } = JSON.parse(text);
  if (typeof useRawData !== "boolean") throw configError("useRawData must be a boolean");
  return { useRawData };
}

function send(method, url, payload) {
  const headers = [["accept", "application/json"]];
  if (payload !== undefined) headers.push(["content-type", "application/json"]);
  let response;
  try {
    // The host adds the credential. Never send an authorization header.
    response = httpFetch({
      method, url, headers,
      body: payload === undefined ? undefined : new TextEncoder().encode(JSON.stringify(payload)),
      maxResponseBytes: 2 * 1024 * 1024,
      timeoutMs: 10_000,
    });
  } catch (error) {
    // The host refused or lost the request. The outcome of a write is unknown.
    throw new Error(`request failed: ${error?.payload ?? "host error"}`);
  }
  // Name the status only. Response bodies can contain private data.
  if (response.status < 200 || response.status > 299) throw new Error(`the API returned HTTP ${response.status}`);
  const text = new TextDecoder().decode(response.body);
  if (!text) return { response, body: null };
  try {
    return { response, body: JSON.parse(text) };
  } catch {
    throw new Error("the API returned invalid JSON");
  }
}

function toItems({ response, body }, useRawData) {
  if (useRawData) return [{ status: response.status, headers: Object.fromEntries(response.headers), body }];
  if (body === null) return [{}];
  return (Array.isArray(body) ? body : [body]).map(row => (isObject(row) ? row : { value: row }));
}

function runItem(origin, config) {
  const value = JSON.parse(render("recordId", origin));
  const id = value === null ? "" : String(value).trim();
  if (id === "" || id === "." || id === "..") throw new Error("recordId is empty or invalid");
  return toItems(send("GET", BASE_URL + encodeURIComponent(id)), config.useRawData);
}

function execute(kind, context) {
  if (kind !== KIND) throw configError("unknown node kind");
  const config = readConfig(context.config);
  // The host passes windows of up to 15 items; origins count over the whole input.
  const items = JSON.parse(context.inputs.find(input => input.port === "main")?.items ?? "[]");
  const offset = context.batch?.offset ?? 0;
  const outcomes = [];
  for (let i = 0; i < items.length; i++) {
    const origin = { port: "main", index: offset + i };
    try {
      for (const row of runItem(origin, config)) {
        outcomes.push({ tag: "item", val: { port: "main", item: JSON.stringify(row), origin } });
      }
    } catch (error) {
      const message = String(error?.payload ?? error?.message ?? error);
      if (!context.collectItemErrors) throw executionError(message);
      outcomes.push({ tag: "failure", val: { origin, message } });
    }
  }
  return { tag: "output", val: outcomes };
}

export const node = { descriptors, outputPorts: () => ["main"], execute };
