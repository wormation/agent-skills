# /// script
# requires-python = ">=3.11"
# dependencies = ["wasmtime==45.0.0", "wormation-plugin-sdk==0.7.0"]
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


class ServiceLookups(unittest.TestCase):
    def setUp(self):
        guide = SKILLS / "wormation-plugin-forms/references/choices-and-lookups.md"
        section = guide.read_text().split("### Service-specific GET", 1)[1]
        self.form = json.loads(re.search(r"```json\n(.*?)\n```", section, re.S)[1])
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

    def test_scoped_grant_is_the_route_key(self):
        guide = SKILLS / "wormation-plugin-forms/references/choices-and-lookups.md"
        section = guide.read_text().split("### Scoped GET alternatives", 1)[1]
        routes = json.loads(re.search(r"```json\n(.*?)\n```", section, re.S)[1])
        form = {"fields": [
            {"type": "select", "name": "operation", "label": "Operation",
             "options": [{"value": "product.get", "label": "Get product"}]},
            {"type": "string", "name": "scopeCode", "label": "Store"},
            {"type": "string", "name": "sku", "label": "SKU"},
        ]}
        checked = forms.with_lookup(form, "shop_product", routes["shop_product"])
        self.assertEqual(lab.requirements({**self.row, "schema": checked}), ["choices:shop_product", "http"])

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
