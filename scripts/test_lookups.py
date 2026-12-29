# /// script
# requires-python = ">=3.11"
# dependencies = ["wasmtime==45.0.0", "wormation-plugin-sdk==0.13.0"]
# ///
"""Check the documented picker against the released SDK and the manifest tool."""
import json
import re
import sys
import tomllib
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from wormation_plugin_sdk import forms

SKILLS = Path(__file__).resolve().parents[1] / "skills"
sys.path.insert(0, str(SKILLS / "wormation-plugin-development/scripts"))
import plugin_lab as lab


def documented_form(heading):
    guide = SKILLS / "wormation-plugin-forms/references/choices-and-lookups.md"
    section = guide.read_text().split(f"### {heading}", 1)[1].split("\n### ", 1)[0]
    return json.loads(re.search(r"```json\n(.*?)\n```", section, re.S)[1])


def examples(skill, page, language="json"):
    guide = SKILLS / f"wormation-plugin-{skill}/references/{page}.md"
    return re.findall(rf"```{language}\n(.*?)\n```", guide.read_text(), re.S)


class CreatorExamples(unittest.TestCase):
    def test_form_controls(self):
        for page in ("fields", "conditional-fields", "optional-settings", "column-filters"):
            with self.subTest(page=page):
                schema = json.loads(examples("forms", page)[0])
                self.assertEqual(forms.schema(schema), schema)

    def test_filters_render_per_item(self):
        schema, config = map(json.loads, examples("forms", "column-filters"))
        row = {"kind": "acme.list", "schema": schema, "requires": ["expressions"], "automatic-retry": False}
        case = {"config": config, "inputs": {"main": [
            {"column": "Priority", "expected": 0}, {"column": "Archived", "expected": False}]}}
        host = lab.Host(case, row, {}, lab.requirements(row), True)
        for index, item in enumerate(case["inputs"]["main"]):
            filters = host._render("filters", SimpleNamespace(port="main", index=index))
            self.assertEqual(filters[0], {"name": "Status", "value": "Open"})
            self.assertEqual(filters[1]["name"], item["column"])
            self.assertIs(filters[1]["value"], item["expected"])

    def test_mapper_grant_and_saved_positions(self):
        schema, config = map(json.loads, examples("forms", "column-mapping"))
        self.assertEqual(forms.schema(schema), schema)
        row = {"kind": "acme.write", "schema": schema, "requires": ["http", "expressions"], "automatic-retry": False}
        requires = lab.requirements(row)
        self.assertEqual(requires, ["choices:columns", "expressions", "http"])
        case = {"config": config, "inputs": {"main": [{"id": "A1"}]}}
        host = lab.Host(case, row, {}, requires, True)
        self.assertEqual(host._render("columns", SimpleNamespace(port="main", index=0)), [
            {"name": "ID", "position": 0, "value": "A1", "match": True},
            {"name": "Status", "position": 2, "value": "Open", "match": False},
        ])
        target = schema["fields"][-1]
        for change in ({"widget": "columnFilters"}, {"expression": False},
                       {"templateKeyValues": False}, {"lookupParent": "table"}):
            with self.subTest(change=change), self.assertRaisesRegex(lab.Problem, "invalid lookup target"):
                schema["fields"][-1] = {**target, **change}
                lab.requirements(row)

    def test_header_query_requires_a_literal_parent_field(self):
        schema = json.loads(examples("forms", "column-mapping")[0])
        row = {"kind": "acme.write", "schema": schema, "requires": ["http", "expressions"], "automatic-retry": False}
        route = schema["lookups"]["columns"]
        route["query"] = {"ranges": {"a1Header": "table"}}
        self.assertEqual(lab.requirements(row), ["choices:columns", "expressions", "http"])
        self.assertEqual(forms.schema(schema), schema)
        schema["fields"].append({"name": "late", "type": "string"})
        for spec in ({"a1Header": "late"}, {"a1Header": "missing"}, {"a1Header": "columns"},
                     {"a1Header": "table", "optional": True}):
            route["query"]["ranges"] = spec
            with self.subTest(spec=spec), self.assertRaisesRegex(lab.Problem, "a1Header"):
                lab.requirements(row)

    def test_oauth_picker_matches_manifest(self):
        manifest = tomllib.loads(examples("development", "oauth-permissions", "toml")[0])
        schema = json.loads(examples("development", "oauth-permissions")[0])
        row = {"kind": "acme.records", "schema": forms.schema(schema), "requires": ["http"], "automatic-retry": False}
        self.assertEqual(list(lab.manifest_problems(SimpleNamespace(v3=True), [row], manifest)), [])
        credential, = manifest["credential_types"]
        auth = credential["auth"]
        fields, policy = map(tomllib.loads, examples("forms", "credential-forms", "toml"))
        self.assertEqual(fields["fields"], credential["fields"])
        self.assertEqual(policy, {key: auth[key] for key in ("permissions", "lookup")})
        self.assertEqual(auth["lookup"]["path"], schema["lookups"]["folder"]["path"])
        options = next(f["options"] for f in credential["fields"] if f["name"] == "access")
        self.assertEqual({o["value"] for o in options}, {p["value"] for p in auth["permissions"]})
        self.assertEqual(json.loads(examples("forms", "credential-forms")[0]), schema)

    def test_oauth1_manifest_matches_the_sdk_preset(self):
        manifest = tomllib.loads(examples("development", "oauth1", "toml")[0])
        credential, = manifest["credential_types"]
        binding, = manifest["credential_bindings"]
        method = next(f for f in credential["fields"] if f["name"] == "signature_method")
        spec = {key: credential[key] for key in ("id", "label", "expose", "test_path", "service_url")}
        fragment = forms.connection({**spec, "kind": "oauth1", "kinds": binding["kinds"],
                                     "fields": {"signature_method": {"options": method["options"]}}})
        self.assertEqual(fragment, {key: manifest[key] for key in fragment})

    def test_shared_lookup_needs_one_grant(self):
        schema = documented_form("Scoped GET alternatives (SDK 0.7.0, Wormation 0.67+)")
        schema["lookups"]["shop_product"]["connection"] = ["paas", "oauth1"]
        self.assertEqual(forms.schema(schema), schema)
        row = {"kind": "acme.shop", "schema": schema, "requires": ["http"], "automatic-retry": False}
        self.assertEqual(lab.requirements(row), ["choices:cloud_product", "choices:shop_product", "http"])
        schema["lookups"]["cloud_product"]["connection"] = ["saas", "oauth1"]
        with self.assertRaises(ValueError):
            forms.schema(schema)

    def test_pinned_provider_supplies_the_destination(self):
        row = {"kind": "acme.records", "schema": {}, "requires": ["http", "batch"]}
        plugin = SimpleNamespace(v3=True)
        self.assertTrue(list(lab.advice(plugin, [row], {})))
        self.assertEqual(list(lab.advice(plugin, [row], {"requires_provider": {"id": "records"}})), [])


class ExecutionMetadata(unittest.TestCase):
    def test_retired_interactions(self):
        for caps, schema in [(["approval"], {}), (["http", "expressions"], {"signedResponse": True})]:
            with self.assertRaises(lab.Problem):
                lab.requirements({"kind": "test.info", "schema": schema, "inputs": ["main"],
                                  "requires": caps, "automatic-retry": False})

    def test_metadata_requires_opt_in_and_current_source(self):
        row = {"kind": "test.info", "schema": {"executionMetadata": True},
               "requires": [], "automatic-retry": False}
        with self.assertRaises(lab.Problem):
            lab.requirements(row)
        row["requires"] = ["expressions"]
        requires = lab.requirements(row)
        self.assertEqual(requires, ["execution-metadata", "expressions"])
        case = {"inputs": {"main": [{}]}, "config": {"$execution": "ignored"}}
        host = lab.Host(case, row, {}, requires, True)
        source = SimpleNamespace(port="main", index=0)
        self.assertEqual(host._render("$execution", source),
                         {"adminUiUrl": None, "manual": True, "timezone": "UTC"})
        case["execution"] = {"adminUiUrl": "https://example.org", "secret": "ignored"}
        self.assertEqual(host._render("$execution", source),
                         {"adminUiUrl": "https://example.org", "manual": True, "timezone": "UTC"})
        host.window = range(15, 30)
        with self.assertRaises(lab.Problem):
            host._render("$execution", source)


class ServiceLookups(unittest.TestCase):
    def setUp(self):
        self.form = documented_form("Connection-backed GET")
        self.row = {"kind": "shop.entries", "schema": self.form, "requires": ["http"],
                    "automatic-retry": False}
        self.plugin = SimpleNamespace(v3=True)

    def test_manifest(self):
        checked = forms.with_lookup({"fields": self.form["fields"]}, "id", self.form["lookups"]["id"])
        self.assertEqual(checked, self.form)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "manifest.toml"
            path.write_text('kinds = ["shop.entries"]\nhttp_credential = true\n')
            lab.write_manifest(path, self.plugin, [self.row])
            manifest = tomllib.loads(path.read_text())
        requirements = manifest["execution"]["shop.entries"]["requires"]
        self.assertEqual(requirements, ["choices:id", "http"])
        self.assertEqual(list(lab.manifest_problems(self.plugin, [self.row], manifest)), [])
        requirements.remove("choices:id")
        self.assertEqual(list(lab.manifest_problems(self.plugin, [self.row], manifest)),
                         ["shop.entries: add choices:id to requires"])

    def test_public_download_picker_does_not_grant_http(self):
        form = documented_form("Public GET")
        self.assertEqual(forms.with_lookup({"fields": form["fields"]}, "id", form["lookups"]["id"]), form)
        row = {**self.row, "schema": form, "requires": ["binary-download"]}
        self.assertEqual(lab.requirements(row), ["binary-download", "choices:id"])
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "manifest.toml"
            path.write_text('hosts = ["feeds.example"]\n')
            lab.write_manifest(path, self.plugin, [row])
            manifest = tomllib.loads(path.read_text())
        self.assertEqual(list(lab.manifest_problems(self.plugin, [row], manifest)), [])
        for change in ({"hosts": []}, {"http_credential": True}, {"tenant_hosts": True},
                       {"hosts_from_credentials": True}, {"requires_provider": {}},
                       {"credential_bindings": [{"kinds": [row["kind"]]}]}):
            self.assertTrue(list(lab.manifest_problems(self.plugin, [row], {**manifest, **change})))

    def test_public_map_size_requires_batched_http(self):
        form = documented_form("Public GET")
        form["lookups"]["id"]["bodyMiB"] = 10
        with self.assertRaises(ValueError):
            forms.with_lookup({"fields": form["fields"]}, "id", form["lookups"]["id"])
        row = {**self.row, "schema": form, "inputs": ["main"], "requires": ["batch", "http"]}
        with self.assertRaises(lab.Problem):
            lab.requirements(row)
        form["httpBodyMiB"] = 10
        self.assertEqual(forms.with_lookup({"fields": form["fields"], "httpBodyMiB": 10},
                                           "id", form["lookups"]["id"]), form)
        self.assertEqual(lab.requirements(row), ["batch", "choices:id", "http", "http-body-10m"])
        del form["lookups"]["id"]["mapValues"]
        with self.assertRaises(lab.Problem):
            lab.requirements(row)

    def test_public_route_rejections(self):
        form = documented_form("Public GET")
        route = form["lookups"]["id"]
        for change in ({"publicHost": "127.0.0.1"}, {"publicHost": "feeds.example:443"},
                       {"publicHost": "*.example"}, {"mapValues": False}, {"items": "/data/rows"},
                       {"connection": "token"}, {"search": "q"}, {"page": {}}, {"headers": {}}):
            with self.subTest(change=change), self.assertRaises(lab.Problem):
                lab.requirements({**self.row, "schema": {**form, "lookups": {"id": {**route, **change}}}})
        for second in (self.form["lookups"]["id"], {**route, "publicHost": "other.example"}):
            with self.assertRaises(lab.Problem):
                lab.requirements({**self.row, "schema": {**self.form, "lookups": {"id": route, "project": second}}})

    def test_four_parents_share_one_grant(self):
        names = ["owner", "repository", "pull", "review", "extra", "comment"]
        form = {"fields": [{"name": n, "label": n, "type": "string"} for n in names]}
        route = {"path": "/repos/{owner}/{repository}/pulls/{pull}/reviews/{review}/comments",
                 "items": "", "label": ["/path"], "value": "/id"}
        checked = forms.with_lookup(form, "comment", route)
        self.assertEqual(lab.requirements({**self.row, "schema": checked}), ["choices:comment", "http"])
        with self.assertRaisesRegex(ValueError, "lookups"):
            forms.with_lookup(form, "comment", {**route, "query": {"q": {"field": "extra", "optional": True}}})

    def test_scoped_grants_use_both_route_keys(self):
        form = documented_form("Scoped GET alternatives")
        checked = {"fields": form["fields"]}
        for key, route in form["lookups"].items():
            checked = forms.with_lookup(checked, key, route)
        self.assertEqual(checked, form)
        row = {**self.row, "schema": checked}
        self.assertEqual(lab.requirements(row), ["choices:cloud_product", "choices:shop_product", "http"])
        manifest = {"kinds": [row["kind"]], "protocol": "0.3.0", "execution": lab.policies(self.plugin, [row])}
        manifest["execution"][row["kind"]]["requires"].remove("choices:shop_product")
        self.assertEqual(list(lab.manifest_problems(self.plugin, [row], manifest)),
                         ["shop.entries: add choices:shop_product to requires"])

    def test_scoped_routes_require_disjoint_selectors_on_one_connection(self):
        form = documented_form("Scoped GET alternatives")
        form["lookups"]["cloud_product"]["connection"] = "paas"
        with self.assertRaisesRegex(ValueError, "lookups"):
            forms.schema(form)
        form["fields"][0]["options"].append({"value": "product.list", "label": "List products"})
        form["lookups"]["cloud_product"]["when"] = {"operation": ["product.list"]}
        self.assertEqual(forms.schema(form), form)

    def test_invalid_scope_and_bracketed_parameters(self):
        form = documented_form("Scoped GET alternatives")
        route = form["lookups"]["shop_product"]
        for change in ({"path": "/V1/products"}, {"path": "/{scopeCode}/{scopeCode}/products"},
                       {"search": "searchCriteria"}, {"search": "searchCriteria[currentPage]"},
                       {"search": "q[]"}, {"search": "q%5Bx%5D"}, {"search": "q" + "[x]" * 9}):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "lookups"):
                forms.with_lookup({"fields": form["fields"]}, "shop_product", {**route, **change})

    def test_rejected_combinations(self):
        with self.assertRaisesRegex(lab.Problem, "protocol 0.3.0"):
            lab.policies(SimpleNamespace(v3=False), [self.row])
        with self.assertRaises(lab.Problem):
            lab.requirements({**self.row, "requires": []})
        for change in ({"protectedHttp": {}}, {"lookups": {"unknown": {}}},
                       {"lookups": {"id": None}}, {"fields": self.form["fields"] * 2}):
            with self.subTest(change=change), self.assertRaises(lab.Problem):
                lab.requirements({**self.row, "schema": {**self.form, **change}})

    def test_profiles_keep_separate_requirements(self):
        self.form["fields"][0]["lookup"] = "projects"
        self.assertEqual(lab.requirements(self.row), ["choices:id", "http", "lookup:projects:project"])
        self.form["fields"][1]["lookup"] = "projects"
        with self.assertRaises(lab.Problem):
            lab.requirements(self.row)

    def test_limit_counts_built_in_profiles(self):
        self.form["fields"][0]["lookup"] = "projects"
        for i in range(15):
            name = f"entry{i}"
            self.form["fields"].append({"type": "string", "name": name, "label": name})
            self.form["lookups"][name] = self.form["lookups"]["id"]
        with self.assertRaisesRegex(lab.Problem, "16 lookups"):
            lab.requirements(self.row)
        del self.form["lookups"]["entry14"]
        self.assertEqual(len(lab.requirements(self.row)), 17)  # 16 lookups plus HTTP


if __name__ == "__main__":
    unittest.main()
