# SDK and protocol upgrades

Verify that an upgraded build still matches its manifest and saved nodes.
Applies to SDK 0.13.0, the current release. For `execution-metadata`, use
Wormation 0.73.0+ throughout. Replace retired `approval` and `signed-response`
operations with review links and the built-in Approval node.
For a fourth lookup parent, upgrade the packer, CI verifier, server, editor
and all workers to Wormation 0.68.0+ before installing the plugin.

## Compare contract, component and manifest

SDK, WIT protocol, plugin and host versions are independent. Both WIT contracts
match SDK 0.2.0, so an SDK upgrade alone keeps the world.

1. Check the exact SDK version in `Cargo.lock`, `package-lock.json` or
   `uv.lock`. Use the installed package's WIT. Compare its `node.wit` digest
   with the [release manifest](https://github.com/wormation/plugin-sdk/releases/download/v0.13.0/release.json)
   for that version. For other SDK versions, select the matching release.
2. Rebuild and run `wasm-tools component wit plugin.wasm`. Match the **export**
   to the manifest before packing:

   | Export | World and Rust features with forms | WIT digest key | Manifest |
   |---|---|---|---|
   | `wormation:node/node@0.2.0` | `plugin`, `guest,forms` | `sha256` | Omit `protocol` and `execution` (Wormation 0.26+) |
   | `wormation:node/node@0.3.0` | `plugin-v3`, `guest-v3,forms` | `extensions["wit-v3"].sha256` | `protocol = "0.3.0"` and one matching execution table per kind (0.28+ with protocol enabled) |

3. If the export changed unexpectedly, check the guest imports, Rust features
   or the world passed to jco/componentize-py. Restore the intended build
   and recheck the export. Changing the manifest alone cannot change the WASM.
4. Compare old and new parsed `config-schema` objects. Preserve field order,
   defaults, selector values, expression flags and visibility. Run the SDK
   `schema` check on the whole object, including the 32 KiB UTF-8 limit.
   For large catalogues run this in a native test before packing.

A template can pin `wit/node.wit` in `sdk-wit.sha256` and `wit-v3/node.wit`
separately in `clock-wit.sha256`. Check the file the build actually reads.

SDK 0.6.0 adds helpers for connection-backed `lookups`. Each needs `plugin-v3`,
`http` and one `choices:<field>` manifest entry per route on Wormation
0.62.0+. Existing `lookup:<profile>:<field>[:<parent>]` entries stay intact.
SDK 0.7.0 adds bracketed parameters and scoped alternatives on Wormation
0.67.0+. Use one `choices:<key>` per alternative, including routes that
share a target. Check denial after changing connection or store.
Public lookups require Wormation 0.71.0+ throughout. Use a fixed
`publicHost` and `choices:<field>` on an unbound kind. With SDK 0.9.0
write the form directly and validate it with a compatible packer. SDK
0.10.0 adds helper validation without changing either WIT world.
SDK 0.12.0 validates column mapping lookups and `a1Header`. Both require
Wormation 0.77.0+ throughout, including the packer and CI verifier.
SDK 0.13.0 adds `oauth1` connections and `connection` lists in scoped lookups.
Both require 0.78.0+ throughout. Merging two routes into one changes the
`choices:<key>` entries, so administrators must approve the lookups again.
After replacing a local or Git dependency with a registry pin, rebuild and
record the new component and bundle digests even when the WIT is identical.

## Move to protocol 0.3.0

Switch only for a feature that needs it. Change the guest bindings, world flag,
`protocol` and execution tables together. Upgrade the packer, CI verifier, server
and all workers; an operator then activates the protocol. Release a new package
version and keep the previous one enabled for pinned flows.

[SDK reference](https://docs.wormation.com/wormation/latest/development/sdk.html)
