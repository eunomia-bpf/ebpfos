#!/usr/bin/env python3
"""Focused regression for deterministic Kbuild saved-command normalization."""

from __future__ import annotations

import importlib.util
import pathlib
import sys
import tempfile


ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/component-gen"))
SPEC = importlib.util.spec_from_file_location(
    "source_component", ROOT / "tools/component-gen/source_component.py")
assert SPEC is not None and SPEC.loader is not None
SOURCE_COMPONENT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SOURCE_COMPONENT)


def command_text(source: pathlib.Path, extra: str, postprocess: str = "") -> str:
    return (
        "savedcmd_fixture.o := gcc -nostdinc -D__KERNEL__ -std=gnu11 "
        f"-O2 -m64 {extra} -c -o fixture.o {source}{postprocess}\n\n"
        f"source_fixture.o := {source}\n"
    )


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="ebpfos-saved-command-") as directory:
        kernel_out = pathlib.Path(directory)
        source = kernel_out / "fixture.c"
        command = kernel_out / ".fixture.o.cmd"
        source.write_text("unsigned int fixture(unsigned int v) { return v; }\n",
                          encoding="ascii")
        saved = command_text(
            source, "-mrecord-mcount -mfentry -pg",
            " ; ./tools/objtool/objtool --hacks=jump_label fixture.o")
        command.write_text(saved, encoding="ascii")
        flags, context = SOURCE_COMPONENT.parse_saved_command(command, source,
                                                               kernel_out)
        assert flags == ["-nostdinc", "-D__KERNEL__", "-std=gnu11",
                         "-D__x86_64__", "-D__DISABLE_EXPORTS",
                         "-D__TARGET_ARCH_x86"]
        ignored = {item["flag"]: item["reason"] for item in context["ignored"]}
        assert all(ignored[flag] == "native-codegen-or-diagnostic"
                   for flag in ("-mrecord-mcount", "-mfentry", "-pg"))
        assert len(context["postprocess"]) == 1
        assert context["postprocess"][0]["tool"] == "objtool"
        assert context["saved_command_sha256"] == SOURCE_COMPONENT.sha256_bytes(
            saved.split(":=", 1)[1].splitlines()[0].strip().encode("utf-8"))

        command.write_text(command_text(source, "-munknown-instrumentation"),
                           encoding="ascii")
        try:
            SOURCE_COMPONENT.parse_saved_command(command, source, kernel_out)
        except SOURCE_COMPONENT.SourceComponentError as exc:
            assert "unclassified Kbuild compiler flag" in str(exc)
        else:
            raise AssertionError("unknown Kbuild instrumentation flag was accepted")
    print("SOURCE_COMPONENT_SAVED_COMMAND_PASS instrumentation=3 postprocess=objtool "
          "semantic_flags=PRESERVED unknown=REJECTED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
