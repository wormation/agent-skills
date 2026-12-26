# /// script
# requires-python = ">=3.11"
# dependencies = ["wasmtime==45.0.0", "wormation-plugin-sdk==0.8.0"]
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


class ServiceLookups(unittest.TestCase):
    def setUp(self):
        self.form = documented_form("Service-specific GET")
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
