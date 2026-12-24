"""Scripted API replies for plugin_lab.py. Replace them with the real API's shapes."""
URL = "https://api.acme.example/v1/records/"
BY_ID = {"recordId": "{{ $json.id }}"}


def get(record_id, **reply):
    return {"method": "GET", "url": URL + record_id, **reply}


cases = [
    {"name": "object becomes one item", "items": [{"id": "a"}], "config": BY_ID,
     "http": [get("a", json={"id": "a", "body": "x"})],
     "expect": {"items": [{"id": "a", "body": "x"}], "origins": [0]}},
    {"name": "array is split once", "items": [{"id": "a"}], "config": BY_ID,
     "http": [get("a", json=[{"n": 1}, 2])],
     "expect": {"items": [{"n": 1}, {"value": 2}], "origins": [0, 0]}},
    {"name": "raw data", "items": [{"id": "a"}], "config": {**BY_ID, "useRawData": True},
     "http": [get("a", headers={"etag": "7"}, body="[1]")],
     "expect": {"items": [{"status": 200, "headers": {"etag": "7"}, "body": [1]}]}},
    {"name": "id is one path segment", "items": [{"id": "a/b c"}], "config": BY_ID,
     "http": [get("a%2Fb%20c", json={})], "expect": {"items": [{}]}},
    {"name": "origins continue in the second window", "items": [{"id": n} for n in range(20)], "config": BY_ID,
     "http": [get(str(n), json={"n": n}) for n in range(20)],
     "expect": {"origins": list(range(20)), "requests": 20}},
    {"name": "failure stops the run and hides the body", "items": [{"id": "a"}, {"id": "b"}], "config": BY_ID,
     "http": [get("a", status=404, body="private")],
     "expect": {"error": {"type": "execution", "contains": "404", "excludes": "private"}, "requests": 1}},
    {"name": "failure is collected per item", "items": [{"id": "a"}, {"id": "b"}], "config": BY_ID,
     "continue_on_item_errors": True,
     "http": [get("a", status=500), get("b", json={"id": "b"})],
     "expect": {"items": [{"id": "b"}], "origins": [1], "item_errors": [{"index": 0, "contains": "500"}]}},
    {"name": "missing id", "items": [{}], "config": BY_ID,
     "expect": {"error": {"type": "execution", "contains": "recordId"}, "requests": 0}},
    {"name": "invalid setting", "items": [{"id": "a"}], "config": {**BY_ID, "useRawData": "no"},
     "expect": {"error": {"type": "config", "contains": "useRawData"}, "requests": 0}},
    {"name": "empty input", "items": [], "config": BY_ID, "expect": {"items": [], "requests": 0}},
]
