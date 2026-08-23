#!/usr/bin/env python3
"""Create one coherent root-candidate plan mutant."""

from __future__ import annotations

import argparse
import json
import pathlib


def write(path: pathlib.Path, value: dict) -> None:
    path.write_text(json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "mode",
        choices=(
            "ordinary-koperation-forgery",
            "missing-source-binding",
            "forged-koperation-binding",
            "lost-provenance",
            "publication-slot-forgery",
        ),
    )
    parser.add_argument("plan", type=pathlib.Path)
    args = parser.parse_args()
    value = json.loads(args.plan.read_text())
    candidates = value["planned_candidates"]
    source = next(
        item for item in candidates if item["plan_kind"] == "source-llvm-canonical-bpf"
    )
    koperation = next(
        item
        for item in candidates
        if item["plan_kind"] == "explicit-koperation-derived-cache"
    )
    if args.mode == "ordinary-koperation-forgery":
        source["plan_kind"] = "explicit-koperation-derived-cache"
        source["classification_source"] = "explicit-koperation-certificate-v1"
    elif args.mode == "missing-source-binding":
        candidates.remove(source)
        value["counts"]["canonical_bpf_planned"] -= 1
    elif args.mode == "forged-koperation-binding":
        koperation["classification_binding_sha256"] = "sha256:" + "0" * 64
    elif args.mode == "lost-provenance":
        del source["classification_source"]
    else:
        value["publication_slots"] = [{"root_id": source["root_id"]}]
        value["counts"]["publication_slots"] = 1
        value["publication_ready"] = True
    write(args.plan, value)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
