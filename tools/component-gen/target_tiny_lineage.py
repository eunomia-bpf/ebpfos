#!/usr/bin/env python3
"""Record exact tinyconfig -> seed -> diagnostic Kconfig lineage."""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import subprocess
import sys


CONFIG_RE = re.compile(r"^(CONFIG_[A-Z0-9_]+)=(.*)$")
DISABLED_RE = re.compile(r"^# (CONFIG_[A-Z0-9_]+) is not set$")
REASON_PREFIX = "# reason: "


class LineageError(ValueError):
    pass


def fail(message: str) -> None:
    raise LineageError(message)


def sha256(path: pathlib.Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def config(path: pathlib.Path) -> dict[str, str]:
    result: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        match = CONFIG_RE.fullmatch(line)
        if match:
            result[match.group(1)] = match.group(2)
            continue
        match = DISABLED_RE.fullmatch(line)
        if match:
            result[match.group(1)] = "n"
    return result


def fragment(path: pathlib.Path) -> list[dict[str, str]]:
    declarations: list[dict[str, str]] = []
    reason: str | None = None
    seen: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith(REASON_PREFIX):
            reason = line.removeprefix(REASON_PREFIX).strip()
            continue
        match = CONFIG_RE.fullmatch(line) or DISABLED_RE.fullmatch(line)
        if not match:
            continue
        symbol = match.group(1)
        value = match.group(2) if line[0] != "#" else "n"
        if not reason or symbol in seen:
            fail(f"missing reason or duplicate fragment symbol: {symbol}")
        declarations.append({"symbol": symbol, "value": value, "reason": reason})
        seen.add(symbol)
        reason = None
    if not declarations:
        fail(f"empty config fragment: {path}")
    return declarations


def delta(before: dict[str, str], after: dict[str, str]) -> list[dict[str, str]]:
    return [{"symbol": symbol, "from": before.get(symbol, "n"),
             "to": after.get(symbol, "n")}
            for symbol in sorted(before.keys() | after.keys())
            if before.get(symbol, "n") != after.get(symbol, "n")]


def relative(root: pathlib.Path, path: pathlib.Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        fail(f"input is outside repository root: {path}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    parser.add_argument("--kernel", required=True)
    parser.add_argument("--baseline", required=True)
    parser.add_argument("--seed-fragment", required=True)
    parser.add_argument("--seed-config", required=True)
    parser.add_argument("--diagnostic-fragment", required=True)
    parser.add_argument("--diagnostic-config", required=True)
    parser.add_argument("--seed-vmlinux", required=True)
    parser.add_argument("--runtime-object", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    try:
        root = pathlib.Path(args.root).resolve()
        kernel = pathlib.Path(args.kernel).resolve()
        paths = {name: pathlib.Path(getattr(args, name)).resolve() for name in
                 ("baseline", "seed_fragment", "seed_config",
                  "diagnostic_fragment", "diagnostic_config", "seed_vmlinux",
                  "runtime_object")}
        for path in paths.values():
            if not path.is_file() or path.is_symlink():
                fail(f"input must be a regular non-symlink file: {path}")
        baseline = config(paths["baseline"])
        seed = config(paths["seed_config"])
        diagnostic = config(paths["diagnostic_config"])
        seed_declared = fragment(paths["seed_fragment"])
        diagnostic_declared = fragment(paths["diagnostic_fragment"])
        for declared, resolved, layer in ((seed_declared, seed, "seed"),
                                           (diagnostic_declared, diagnostic,
                                            "diagnostic_transport")):
            for item in declared:
                if resolved.get(item["symbol"], "n") != item["value"]:
                    fail(f"{layer} declaration did not resolve: {item['symbol']}")
        for item in seed_declared:
            if diagnostic.get(item["symbol"], "n") != item["value"]:
                fail(f"diagnostic transport changed seed symbol: {item['symbol']}")
        object_dir = paths["runtime_object"].parent
        objects = sorted(path.name for path in object_dir.glob("*.o") if path.is_file())
        if objects != ["runtime_root.o"]:
            fail(f"seed native nucleus object set is not minimal: {objects}")
        seed_koperation = seed.get("CONFIG_EBPFOS_KOPERATION", "n")
        diagnostic_koperation = diagnostic.get("CONFIG_EBPFOS_KOPERATION", "n")
        if seed_koperation != "n" or diagnostic_koperation != "n":
            fail("legacy KOperation executor entered the target config")
        koperation_executor = "NOT_PRESENT"
        kernel_commit = subprocess.check_output(
            ["git", "-C", str(kernel), "rev-parse", "HEAD"], text=True).strip()
        if not re.fullmatch(r"[0-9a-f]{40}", kernel_commit):
            fail("kernel commit identity is invalid")
        record = {
            "artifact_kind": "ebpfos-target-tiny-config-lineage",
            "format_version": 1,
            "kernel_commit": kernel_commit,
            "baseline": {
                "generator": "make ARCH=x86_64 tinyconfig",
                "config_sha256": sha256(paths["baseline"]),
            },
            "layers": {
                "seed": {
                    "fragment": relative(root, paths["seed_fragment"]),
                    "fragment_sha256": sha256(paths["seed_fragment"]),
                    "resolved_config_sha256": sha256(paths["seed_config"]),
                    "declared_symbols": seed_declared,
                    "resolved_delta": delta(baseline, seed),
                },
                "diagnostic_transport": {
                    "fragment": relative(root, paths["diagnostic_fragment"]),
                    "fragment_sha256": sha256(paths["diagnostic_fragment"]),
                    "resolved_config_sha256": sha256(paths["diagnostic_config"]),
                    "declared_symbols": diagnostic_declared,
                    "resolved_delta": delta(seed, diagnostic),
                },
            },
            "seed_native_nucleus": {
                "objects": objects,
                "vmlinux_sha256": sha256(paths["seed_vmlinux"]),
                "runtime_root_object_sha256": sha256(paths["runtime_object"]),
                "koperation_executor": koperation_executor,
                "koperation_resolved_config": {
                    "seed": seed_koperation,
                    "diagnostic_transport": diagnostic_koperation,
                },
            },
            "boundary": {
                "native_seed_boot": "NOT_REQUIRED",
                "native_diagnostic_boot": "DIAGNOSTIC_ONLY",
                "donor_handoff": "NOT_PERFORMED",
                "roles_closed": 0,
            },
        }
        output = pathlib.Path(args.output).resolve()
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(canonical(record))
        print("EBPFOS_TARGET_TINY_LINEAGE_PASS tinyconfig=%s seed=%s diagnostic=%s "
              "seed_objects=runtime_root.o koperation_executor=NOT_PRESENT" %
              (record["baseline"]["config_sha256"],
               record["layers"]["seed"]["resolved_config_sha256"],
               record["layers"]["diagnostic_transport"]["resolved_config_sha256"]))
    except (LineageError, OSError, subprocess.CalledProcessError) as error:
        print(f"target-tiny-lineage: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
