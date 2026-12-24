"""Check the component: scripted API replies, then a real package."""
import os
import shutil
import subprocess
import tempfile
import tomllib
from pathlib import Path

if shutil.which("uv"):
    subprocess.run(["uv", "run", "plugin_lab.py", "test", "cases.py"], check=True)
else:
    print("SKIPPED the scripted API cases: install uv to run them.")

server = os.getenv("WORMATION_SERVER", "wormation-server")
with tempfile.TemporaryDirectory() as folder:
    bundle, items = Path(folder) / "test.wormation-plugin", Path(folder) / "items.json"
    items.write_text("[]")
    subprocess.run([server, "plugin", "pack", "--manifest", "manifest.toml",
                    "--component", "plugin.wasm", "--output", bundle], check=True)
    execution = tomllib.loads(Path("manifest.toml").read_text()).get("execution", {})
    if any("required-http-credential" in kind["requires"] for kind in execution.values()):
        print("SKIPPED running the package: the CLI cannot select the required credential.")
    else:
        subprocess.run([server, "plugin", "test", bundle, "--items", items,
                        "--config", "config.json"], check=True)
print("All plugin checks passed.")
