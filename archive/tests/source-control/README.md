# Retired Source control check

The production check and its Python control were intentionally disconnected
and removed in `c18eba53b742` on 2026-11-05. The live compiler registry and
LLVM specification still named their missing target. This directory preserves
the specification, registration, and last source/control from that commit's
parent. They are excluded from pytest and are not built or imported.

Active tests use [the shared pytest entry](../../../tests/README.md). This
archive does not restore the check to the frozen compiler or change behavior.
