# Historical toolchain migration diagnostic

`compare.py` moved byte-for-byte from `tools/toolchain/compare.py` on
2026-11-19. The last live version is in commit `193130b1c3`.
The tracked tree has no caller or current command invoking this module;
`tools/__main__.py` dispatches the current toolchain package directly.
The code map's description and an earlier coordination note were its only
current mentions, rather than callers.

The diagnostic reconstructs older build recipes, copies source and creates
comparison builds. Its original relative-root assumptions remain in the
archived code; this is a historical record, not a relocated executable.
No raw comparison output was moved or removed. The live pointer is
[tools/toolchain/README.md](../../../tools/toolchain/README.md).
