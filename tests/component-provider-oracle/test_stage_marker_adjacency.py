#!/usr/bin/env python3
"""The stage gate matches the success marker by exact adjacency.

scripts/run-selfhost-successor-stage-qemu.sh checks the marker with `grep -F`
on multi-field literals such as 'publication_admission=PASS
successor_owned_state=1 '. Inserting a field between any such pair silently
breaks the gate, and the break only shows up in a four-vCPU run.

This test reconstructs the marker's format strings from the stage's own source
and asserts every literal the gate matches is still a substring of it, so a new
field has to be appended where it cannot displace a pair.
"""

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
STAGE = ROOT / "cmd/ebpfos-selfhost-stage.c"
GATE = ROOT / "scripts/run-selfhost-successor-stage-qemu.sh"


def marker_text(source: str) -> str:
    """Concatenate the C string literals the marker is built from."""
    start = source.index("EBPFOS_SELFHOST_SUCCESSOR_STAGE_PASS")
    end = source.index("publication_provider_set=BOUND")
    region = source[start - 200:end + 200]
    pieces = re.findall(r'"((?:[^"\\]|\\.)*)"', region)
    return "".join(piece.replace("\\n", "\n").replace('\\"', '"')
                   for piece in pieces)


def gate_literals(script: str) -> list[str]:
    """Every fixed literal the gate matches against the marker."""
    literals = []
    for match in re.finditer(r"grep -F (?:'([^']*)'|\"([^\"]*)\")", script):
        literal = match.group(1) or match.group(2) or ""
        # Literals carrying a shell expansion are resolved at run time; only
        # their fixed prefix is checkable here.
        if "$" in literal:
            continue
        literals.append(literal)
    return literals


def main() -> int:
    source = STAGE.read_text(encoding="utf-8")
    marker = marker_text(source)
    script = GATE.read_text(encoding="utf-8")

    # The gate matches rendered output and the marker is a format string, so
    # their values differ by construction.  Adjacency is a property of the
    # field names alone: compare the ordered field-name sequences and require
    # each gate literal's names to appear contiguously in the marker's.
    def field_names(text: str) -> list[str]:
        return re.findall(r"([A-Za-z_][A-Za-z0-9_]*)=", text)

    marker_fields = field_names(marker)

    def contiguous(needle: list[str]) -> bool:
        if not needle:
            return False
        for index in range(len(marker_fields) - len(needle) + 1):
            if marker_fields[index:index + len(needle)] == needle:
                return True
        return False

    checked = 0
    for literal in gate_literals(script):
        names = field_names(literal)
        # Only literals naming marker fields apply; the gate also greps its
        # own printed summary, which shares no field with the marker.
        if not names or not all(name in marker_fields for name in names):
            continue
        assert contiguous(names), (
            f"the stage gate matches {literal!r} by adjacency and the marker "
            f"no longer places {names} contiguously")
        checked += 1
    assert checked >= 5, f"expected several adjacency literals, checked {checked}"

    # The new evidence is present and sits after the last adjacency-checked
    # pair, so it cannot have split one.
    assert "publication_provider_set=BOUND" in marker
    assert "publication_providers=3" in marker
    assert marker.index("root_publication=NOT_PERFORMED execution_ready=0") < \
        marker.index("publication_provider_set=BOUND"), (
        "the provider-set evidence must be appended after the checked fields")

    print("EBPFOS_STAGE_MARKER_ADJACENCY_PASS "
          f"gate_literals_checked={checked}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
