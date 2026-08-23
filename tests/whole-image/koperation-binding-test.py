#!/usr/bin/env python3
"""Focused negative tests for explicit declarative KOperation inventory inputs."""

from __future__ import annotations

import argparse
import json
import pathlib
import shutil
import sys
import tempfile
from argparse import Namespace


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tool", required=True, type=pathlib.Path)
    parser.add_argument("--generator", required=True, type=pathlib.Path)
    parser.add_argument("--spec", required=True, type=pathlib.Path)
    parser.add_argument("--certificate", required=True, type=pathlib.Path)
    parser.add_argument("--assembly", required=True, type=pathlib.Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.tool.resolve().parent))
    import whole_image  # pylint: disable=import-error,import-outside-toplevel

    def inputs(certificate: pathlib.Path, assembly: pathlib.Path) -> Namespace:
        return Namespace(
            koperation_generator=str(args.generator),
            koperation_spec=str(args.spec),
            koperation_certificate=str(certificate),
            koperation_assembly=str(assembly),
        )

    bindings, records = whole_image.koperation_bindings(
        inputs(args.certificate, args.assembly)
    )
    if len(bindings) != 3 or len(records) != 1:
        raise SystemExit("exact declarative KOperation inputs were not bound")

    with tempfile.TemporaryDirectory(prefix="ebpfos-kop-binding-") as value:
        temporary = pathlib.Path(value)
        certificate = temporary / "certificate.json"
        assembly = temporary / "generated.S"
        shutil.copyfile(args.certificate, certificate)
        shutil.copyfile(args.assembly, assembly)

        forged = json.loads(certificate.read_text())
        forged["operations"][0]["semantic_sha256"] = "0" * 64
        certificate.write_text(
            json.dumps(forged, sort_keys=True, separators=(",", ":")) + "\n"
        )
        try:
            whole_image.koperation_bindings(inputs(certificate, assembly))
        except whole_image.WholeImageError:
            pass
        else:
            raise SystemExit("forged KOperation certificate passed replay")

        shutil.copyfile(args.certificate, certificate)
        text = assembly.read_text()
        assembly.write_text(text.replace("0x0f, 0x20, 0xd8", "0x0f, 0x20, 0xe0", 1))
        try:
            whole_image.koperation_bindings(inputs(certificate, assembly))
        except whole_image.WholeImageError:
            pass
        else:
            raise SystemExit("forged KOperation native assembly passed replay")

        link = temporary / "certificate-link.json"
        link.symlink_to(args.certificate.resolve())
        try:
            whole_image.koperation_bindings(inputs(link, args.assembly))
        except whole_image.WholeImageError:
            pass
        else:
            raise SystemExit("symlinked KOperation input was accepted")

    print(
        "WHOLE_IMAGE_KOP_BINDING_PASS operations=3 replay=EXACT "
        "certificate_drift=REJECTED native_drift=REJECTED symlink=REJECTED"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
