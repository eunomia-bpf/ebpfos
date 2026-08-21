#!/usr/bin/env python3
"""Table-driven aggregate KOperation proof mutants and legacy compatibility."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import pathlib
import re


def load(path: pathlib.Path) -> dict:
    return json.loads(path.read_text(encoding="ascii"))


def wire(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode("ascii")


def store(directory: pathlib.Path, group: str, name: str, value: object) -> None:
    (directory / f"{group}-{name}.json").write_bytes(wire(value))


def mutate(args: argparse.Namespace) -> None:
    output = pathlib.Path(args.output)
    base = load(pathlib.Path(args.certificate))
    generator = load(pathlib.Path(args.generator))
    contract = load(pathlib.Path(args.contract))

    def changed(source: dict, function) -> dict:
        value = copy.deepcopy(source)
        function(value)
        return value

    certificate_mutants = {
        "missing-proof": changed(base, lambda value: value["operation_proofs"].pop()),
        "duplicate-proof": changed(base, lambda value: value["operation_proofs"].append(
            copy.deepcopy(value["operation_proofs"][0]))),
        "forged-proof-hash": changed(base, lambda value: value["operation_proofs"][0]
                                     ["runtime"]["fields"].update(proof_sha256="f" * 64)),
        "wrong-entity-id": changed(base, lambda value: value["operation_proofs"][0]
                                  ["entity"].update(entity_id="sha256:" + "0" * 64)),
        "wrong-entity-sha": changed(base, lambda value: value["operation_proofs"][0]
                                   ["entity"].update(entity_sha256="sha256:" + "0" * 64)),
        "native-trace": changed(base, lambda value: value["operation_proofs"][1]
                                ["native_trace"].update(architecture_observations=sorted(
                                    value["operation_proofs"][1]["native_trace"]
                                    ["architecture_observations"] + ["forged"]))),
        "missing-negative": changed(base, lambda value: value.update(negative_evidence=[])),
        "coherent-drift": changed(base, lambda value: value["negative_evidence"][0]
                                  ["fields"].update(drift_attempt_delta="1")),
    }
    for name, value in certificate_mutants.items():
        store(output, "certificate", name, value)

    generator_mutants = {
        "native-trace-stale-obligation": changed(
            generator, lambda value: value["operations"][1]["native_trace"].update(
                architecture_observations=sorted(value["operations"][1]["native_trace"]
                                                 ["architecture_observations"] + ["forged"]))),
        "obligation-stale-equivalence": changed(
            generator, lambda value: value["operations"][1]["equivalence_obligation"]
            .update(result="forged-result")),
    }
    for name, value in generator_mutants.items():
        store(output, "generator", name, value)

    contract_mutants = {
        "missing-run": changed(contract, lambda value: value["runs"].pop()),
        "duplicate-proof": changed(contract, lambda value: value["proofs"].append(
            copy.deepcopy(value["proofs"][0]))),
        "coherent-drift": changed(contract, lambda value: value["negative_evidence"][0]
                                  ["fields"].update(drift_attempt_delta="1")),
    }
    for name, value in contract_mutants.items():
        store(output, "contract", name, value)


def sha256(path: pathlib.Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def legacy(args: argparse.Namespace) -> None:
    certificate_path = pathlib.Path(args.certificate)
    certificate = load(certificate_path)
    if certificate_path.read_bytes() != wire(certificate):
        raise ValueError("legacy certificate is not canonical JSON")
    proofs = certificate.get("operation_proofs")
    counts = certificate.get("counts", {})
    if (certificate.get("artifact_kind") != "ebpfos-whole-image-koperation-certificate"
            or certificate.get("execution_proof_complete") is not False
            or certificate.get("terminal_zero_donor_certificate") is not False
            or not isinstance(proofs, list) or len(proofs) != 1
            or counts.get("proved_operations") != 1
            or counts.get("whole_image_entity_proofs_proved") != 1):
        raise ValueError("legacy certificate boundary changed")
    manifest = pathlib.Path(args.manifest) / "whole-image.manifest.json"
    if certificate["inventory"]["manifest_sha256"] != sha256(manifest):
        raise ValueError("legacy inventory identity changed")
    proof = proofs[0]
    evidence = proof["evidence"]
    run = pathlib.Path(args.results) / evidence["run_id"]
    for name, digest in evidence["raw_sha256"].items():
        if sha256(run / name) != digest:
            raise ValueError(f"legacy raw artifact changed: {name}")
    lines = [(line.rstrip("\r")) for line in
             (run / "stdout.log").read_text(encoding="utf-8").splitlines()]
    matches = [line for line in lines if line.startswith("EBPFOS_KOPERATION_PASS ")]
    if len(matches) != 1:
        raise ValueError("legacy success marker is missing or duplicated")
    fields = dict(item.split("=", 1) for item in matches[0].split()[1:])
    expected = {
        "operation": proof["name"], "semantic_sha256": proof["semantic_sha256"],
        "native_sha256": proof["native_bytes_sha256"],
        "equivalence_sha256": proof["equivalence_sha256"],
        "proof_sha256": evidence["proof_program_sha256"], "verifier": "ADMITTED",
    }
    if any(fields.get(key) != value for key, value in expected.items()):
        raise ValueError("legacy runtime marker changed")
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", proof["entity"]["entity_id"]):
        raise ValueError("legacy entity identity is malformed")
    print("WHOLE_IMAGE_KOPERATION_LEGACY_COMPAT_PASS operation=page-table.read-cr3-root")


def duplicate_target(args: argparse.Namespace) -> None:
    directory = pathlib.Path(args.manifest)
    certificate = load(pathlib.Path(args.certificate))
    target = certificate["operation_proofs"][0]["entity"]["entity_id"]
    entities = directory / "entities.ndjson"
    duplicate = None
    with entities.open("r", encoding="ascii") as source:
        for line in source:
            record = json.loads(line)
            if record.get("id") == target:
                duplicate = line
                break
    if duplicate is None:
        raise ValueError("duplicate-target fixture cannot find the proved entity")
    with entities.open("a", encoding="ascii") as output:
        output.write(duplicate)
    manifest_path = directory / "whole-image.manifest.json"
    manifest = load(manifest_path)
    artifact = manifest["artifacts"]["entities.ndjson"]
    artifact["bytes"] = entities.stat().st_size
    artifact["records"] += 1
    artifact["sha256"] = sha256(entities)
    manifest_path.write_bytes(wire(manifest))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    mutants = commands.add_parser("mutate")
    for name in ("certificate", "generator", "contract", "output"):
        mutants.add_argument("--" + name, required=True)
    old = commands.add_parser("legacy")
    for name in ("certificate", "manifest", "results"):
        old.add_argument("--" + name, required=True)
    duplicate = commands.add_parser("duplicate-target")
    for name in ("certificate", "manifest"):
        duplicate.add_argument("--" + name, required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.command == "mutate":
        mutate(args)
    elif args.command == "legacy":
        legacy(args)
    else:
        duplicate_target(args)


if __name__ == "__main__":
    main()
