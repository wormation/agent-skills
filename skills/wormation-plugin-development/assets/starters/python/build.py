"""Compile guest.py into plugin.wasm."""
import subprocess
from pathlib import Path

import wormation_plugin_sdk as sdk

subprocess.run([
    "componentize-py", "-d", str(sdk.wit_v3_path()), "-w", "plugin-v3", "componentize",
    "-p", ".", "-p", str(Path(sdk.__file__).parent.parent),
    "--stub-wasi", "guest", "-o", "plugin.wasm",
], check=True)
