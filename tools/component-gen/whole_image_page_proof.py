#!/usr/bin/env python3
"""Bind an exact executable-page batch to real verifier/native KVM evidence."""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import shlex
import shutil
import sys
import tempfile
import types
from typing import Any, Mapping, Sequence

import whole_image
import whole_image_pages


class ProofError(ValueError):
    pass


def fail(message: str) -> None:
    raise ProofError(message)


def load(path: pathlib.Path, what: str, canonical: bool = True) -> dict[str, Any]:
    try:
        value = whole_image.load_json(path)
        if canonical and path.read_bytes() != whole_image.canonical_bytes(value):
            fail(f"{what} is not canonical JSON")
        return value
    except (OSError, whole_image.WholeImageError) as error:
        raise ProofError(f"cannot read {what}: {error}") from error


def marker(lines: Sequence[str], prefix: str, many: bool = False) -> list[dict[str, str]]:
    matches = [line for line in lines if line.startswith(prefix + " ")]
    if not matches or (not many and len(matches) != 1):
        fail(f"expected {'one or more' if many else 'exactly one'} {prefix} markers")
    result = []
    for line in matches:
        fields = {}
        for item in line.split()[1:]:
            if "=" not in item:
                fail(f"malformed {prefix} marker")
            key, value = item.split("=", 1)
            if not key or not value or key in fields:
                fail(f"duplicate or empty {prefix} marker field")
            fields[key] = value
        result.append(fields)
    return result


def integer(value: str, what: str) -> int:
    if not re.fullmatch(r"0|[1-9][0-9]*", value):
        fail(f"{what} is not a canonical nonnegative integer")
    return int(value)


def parse_header_macros(lines: Sequence[str]) -> dict[str, str]:
    values = {}
    pattern = re.compile(r'^#define (EBPFOS_BULK_[A-Z0-9_]+) "([^"]+)"$')
    for line in lines:
        match = pattern.fullmatch(line)
        if match:
            values[match.group(1)] = match.group(2)
    required = {
        "EBPFOS_BULK_PROGRAM_SET_SHA256", "EBPFOS_BULK_ENCODING_SET_SHA256",
        "EBPFOS_BULK_SEMANTIC_SHA256", "EBPFOS_BULK_FRAGMENT_SHA256",
        "EBPFOS_BULK_PAGE_SHA256", "EBPFOS_BULK_INVENTORY_SHA256",
        "EBPFOS_BULK_SOURCE_SHA256", "EBPFOS_BULK_RELOCATIONS_SHA256",
        "EBPFOS_BULK_OBLIGATION_CLOSURE_SHA256",
    }
    if set(values) != required:
        fail("generated header commitment set is incomplete or unexpected")
    return values


def header_macros(path: pathlib.Path) -> dict[str, str]:
    return parse_header_macros(path.read_text(encoding="ascii").splitlines())


def option(command: Sequence[str], name: str) -> str:
    positions = [index for index, value in enumerate(command) if value == name]
    if len(positions) != 1 or positions[0] + 1 >= len(command):
        fail(f"KVM command does not contain exactly one complete {name} option")
    return command[positions[0] + 1]


def run_evidence(args: argparse.Namespace, macros: Mapping[str, str],
                 programs: Sequence[Mapping[str, Any]], encodings: int) -> dict[str, Any]:
    directory = pathlib.Path(args.result).resolve()
    status = load(directory / "status.json", "KVM status", False)
    source = load(directory / "source.json", "source identity", False)
    kernel = load(directory / "kernel.json", "kernel identity", False)
    artifacts = load(directory / "artifacts.json", "KVM image identities", False)
    if (set(source) != {"commit", "dirty", "repository", "run_id"}
            or set(kernel) != {"commit", "dirty", "release"}
            or set(artifacts) != {"initramfs_sha256", "kernel_image_sha256"}
            or status != {"exit_code": 0, "reason": "", "state": "completed"}
            or source.get("commit") != args.expected_parent or source.get("dirty") is not False
            or kernel.get("commit") != args.expected_kernel or kernel.get("dirty") is not False
            or source.get("run_id") != directory.name):
        fail("KVM result is not a clean exact completed run")
    command_path = directory / "command.txt"
    command = shlex.split(command_path.read_text(encoding="utf-8"))
    kernel_image = pathlib.Path(args.bzimage).resolve()
    initramfs = pathlib.Path(args.initramfs).resolve()
    if (pathlib.Path(option(command, "-kernel")).resolve() != kernel_image
            or pathlib.Path(option(command, "-initrd")).resolve() != initramfs
            or option(command, "-smp") != "4"
            or "-enable-kvm" not in command
            or option(command, "-cpu") != "host"
            or artifacts != {"initramfs_sha256": whole_image.sha256_file(initramfs)[7:],
                             "kernel_image_sha256": whole_image.sha256_file(kernel_image)[7:]}):
        fail("KVM command or image identity differs from exact inputs")
    lines = (directory / "stdout.log").read_text(encoding="utf-8", errors="strict")
    lines = [line.strip("\r") for line in lines.splitlines()]
    if (not any("Hypervisor detected: KVM" in line for line in lines)
            or "EBPFOS_TEST_PASS" not in lines):
        fail("KVM or aggregate guest completion marker is absent")
    evidence = marker(lines, "EBPFOS_BULK_PROOF_PROGRAM", many=True)
    by_id = {program["id"]: program for program in programs}
    seen_ids = set()
    bpf_ids = set()
    for item in evidence:
        if set(item) != {"advance", "bpf_id", "preconditions", "proof_sha256",
                         "simulator_state_transition", "stable_id",
                         "verifier_log_sha256"}:
            fail("bulk program evidence fields are incomplete or unexpected")
        program = by_id.get(item["stable_id"])
        bpf_id = integer(item["bpf_id"], "runtime BPF program id")
        if (program is None or program["id"] in seen_ids or not bpf_id
                or bpf_id in bpf_ids or integer(item["advance"], "program advance") !=
                program["advance"] or item["proof_sha256"] != program["insns_sha256"]
                or not re.fullmatch(r"sha256:[0-9a-f]{64}", item["verifier_log_sha256"])
                or item["simulator_state_transition"] != "EXACT"
                or item["preconditions"] != "ENFORCED"):
            fail("bulk program evidence is duplicate, stale, or incomplete")
        seen_ids.add(program["id"])
        bpf_ids.add(bpf_id)
    if seen_ids != set(by_id):
        fail("not every generated program has verifier admission evidence")
    stale = marker(lines, "EBPFOS_BULK_PROOF_STALE_PASS")[0]
    summary = marker(lines, "EBPFOS_BULK_PROOF_PASS")[0]
    native = marker(lines, "EBPFOS_BULK_PROOF_NATIVE_PASS")[0]
    closure = marker(lines, "EBPFOS_BULK_PROOF_CLOSURE_PASS")[0]
    source_marker = marker(lines, "EBPFOS_BULK_PROOF_SOURCE_PASS")[0]
    count = len(programs)
    if (stale != {"expected_program_set": macros["EBPFOS_BULK_PROGRAM_SET_SHA256"],
                  "load_delta": "0"}
            or set(summary) != {"admitted", "encoding_set", "encodings",
                                "native_executed", "page_claim", "program_set",
                                "programs", "retired", "simulator_state_exact"}
            or any(integer(summary[key], key) != count
                   for key in ("admitted", "programs", "retired", "simulator_state_exact"))
            or any(integer(summary[key], key) != encodings
                   for key in ("encodings", "native_executed"))
            or summary["program_set"] != macros["EBPFOS_BULK_PROGRAM_SET_SHA256"]
            or summary["encoding_set"] != macros["EBPFOS_BULK_ENCODING_SET_SHA256"]
            or summary["page_claim"] != "NOT_MADE"):
        fail("bulk batch summary or stale-program rollback is not exact")
    if (native != {"control_effect": "DECLARED_NONE",
                   "gpr_state_exact": str(encodings),
                   "memory_guard": str(encodings), "rflags": str(encodings),
                   "rflags_ptrace_mask": "TF,RF", "rip_fallthrough": str(encodings)}):
        fail("native encoding state oracle does not cover the exact encoding set")
    expected_closure = {
        "fragments": macros["EBPFOS_BULK_FRAGMENT_SHA256"],
        "pages": macros["EBPFOS_BULK_PAGE_SHA256"],
        "semantic": macros["EBPFOS_BULK_SEMANTIC_SHA256"],
    }
    expected_source = {
        "inventory": macros["EBPFOS_BULK_INVENTORY_SHA256"],
        "obligation_closure": macros["EBPFOS_BULK_OBLIGATION_CLOSURE_SHA256"],
        "relocations": macros["EBPFOS_BULK_RELOCATIONS_SHA256"],
        "source": macros["EBPFOS_BULK_SOURCE_SHA256"],
    }
    if closure != expected_closure or source_marker != expected_source:
        fail("KVM markers differ from the exact semantic/image closure")
    raw = {}
    for name in ("artifacts.json", "command.txt", "kernel.json", "source.json",
                 "status.json", "stdout.log"):
        raw[name] = whole_image.sha256_file(directory / name)
    return {
        "bpf_runtime_ids": sorted(bpf_ids), "dirty": False,
        "initramfs_sha256": whole_image.sha256_file(initramfs),
        "kernel_commit": kernel["commit"], "kernel_image_sha256":
        whole_image.sha256_file(kernel_image), "kernel_release": kernel["release"],
        "parent_commit": source["commit"], "programs_admitted": count,
        "raw_sha256": raw, "real_kvm": True, "run_id": directory.name,
        "status": "completed", "vcpus": 4,
    }


def build(args: argparse.Namespace) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    batch = pathlib.Path(args.batch).resolve()
    manifest = load(batch / "page-obligations.manifest.json", "page manifest")
    programs = list(whole_image.lines(batch / "proof-programs.ndjson"))
    instances = list(whole_image.lines(batch / "semantic-instances.ndjson"))
    semantic_path = pathlib.Path(args.semantics).resolve()
    semantic = whole_image_pages.semantics(semantic_path)
    semantic_sha = whole_image.sha256_file(semantic_path)
    if (manifest.get("generated_header_sha256") !=
            whole_image.sha256_file(batch / "proof-batch.h")
            or manifest.get("semantic_engine_sha256") != semantic_sha):
        fail("page batch header or semantics differs from its manifest")
    for name in ("page-obligations.ndjson", "fragment-proofs.ndjson",
                 "proof-programs.ndjson", "semantic-instances.ndjson"):
        artifact = manifest.get("artifacts", {}).get(name)
        path = batch / name
        if (not isinstance(artifact, dict) or path.stat().st_size != artifact.get("bytes")
                or whole_image.sha256_file(path) != artifact.get("sha256")):
            fail(f"{name} differs from the page manifest")
    # Rebuild the complete batch from the caller-supplied current inventory and
    # vmlinux before trusting either its header or runtime evidence.  collect()
    # streams entities.ndjson once and derives every fragment and page from the
    # exact basic-block, section, relocation, and source-image closure.
    exact_args = types.SimpleNamespace(
        manifest_dir=args.inventory, vmlinux=args.vmlinux,
        semantics=args.semantics, objdump=args.objdump)
    expected, pages, fragments, exact_programs, exact_instances = \
        whole_image_pages.collect(exact_args)
    expected["obligation_closure_sha256"] = whole_image.sha256_bytes(
        whole_image.canonical_bytes(expected))
    expected_header = whole_image_pages.header_bytes(
        exact_programs, exact_instances, semantic, expected)
    expected["generated_header_sha256"] = whole_image.sha256_bytes(expected_header)
    if manifest != expected or programs != exact_programs or \
            instances != exact_instances or \
            (batch / "proof-batch.h").read_bytes() != expected_header:
        fail("page batch does not recompute from exact decoded vmlinux fragments")
    macros = header_macros(batch / "proof-batch.h")
    exact_macros = parse_header_macros(expected_header.decode("ascii").splitlines())
    if macros != exact_macros:
        fail("generated header does not bind the supplied inventory/image closure")
    programs = exact_programs
    run = run_evidence(args, macros, programs, len(exact_instances))
    statuses = []
    proved_pages = 0
    proved_page_bytes = 0
    for page in pages:
        proved = page["lifted_bytes"] == page["executable_bytes"] and \
            all(program in {item["id"] for item in programs}
                for program in page["program_ids"])
        proved_pages += int(proved)
        proved_page_bytes += page["executable_bytes"] if proved else 0
        statuses.append({
            "execution_proof_complete": proved,
            "executable_bytes": page["executable_bytes"], "id": page["id"],
            "proved_fragment_bytes": page["lifted_bytes"],
            "source_page_sha256": page["executable_bytes_sha256"],
            "status": "proved" if proved else "required-unproved",
            "unproved_bytes": page["executable_bytes"] - page["lifted_bytes"],
        })
    total_pages = len(pages)
    total_bytes = sum(page["executable_bytes"] for page in pages)
    fragment_bytes = sum(fragment["native_size"] for fragment in fragments)
    certificate = {
        "artifact_kind": "ebpfos-whole-image-page-proof-certificate",
        "boundary": {
            "proved": "exact NOP and register-to-register MOV fragments backed by admitted canonical eBPF state transitions and KVM native state oracles",
            "unproved": "every incomplete executable page and every unsupported instruction semantic; root takeover, donor retirement, and the all-eBPF MVP",
        },
        "counts": {
            "fragment_bytes_proved": fragment_bytes,
            "fragment_proofs_proved": len(fragments),
            "page_bytes_proved": proved_page_bytes,
            "page_bytes_required": total_bytes - proved_page_bytes,
            "page_proofs_proved": proved_pages,
            "page_proofs_required": total_pages - proved_pages,
            "pages": total_pages,
            "programs_admitted": len(programs),
            "unproved_native_bytes": total_bytes - fragment_bytes,
        },
        "execution_proof_complete": False, "format_version": 1,
        "native_fallback_policy": "forbidden",
        "page_batch": {
            "manifest_sha256": whole_image.sha256_file(
                batch / "page-obligations.manifest.json"),
            "obligation_closure_sha256": manifest["obligation_closure_sha256"],
            "semantic_sha256": semantic_sha,
            "source_sha256": manifest["source"]["sha256"],
        },
        "run_evidence": run, "terminal_zero_donor_certificate": False,
    }
    return certificate, statuses


def generate(args: argparse.Namespace) -> dict[str, Any]:
    output = pathlib.Path(args.output).resolve()
    if output.exists() or not output.parent.is_dir():
        fail("page-proof output exists or has no parent")
    certificate, statuses = build(args)
    stage = pathlib.Path(tempfile.mkdtemp(prefix=".page-proof.", dir=output.parent))
    try:
        with (stage / "page-proof-status.ndjson").open("wb") as stream:
            for status in statuses:
                stream.write(whole_image.canonical_bytes(status))
        certificate["page_status_sha256"] = whole_image.sha256_file(
            stage / "page-proof-status.ndjson")
        (stage / "page-proof-certificate.json").write_bytes(
            whole_image.canonical_bytes(certificate))
        stage.rename(output)
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    return certificate


def verify(args: argparse.Namespace) -> dict[str, Any]:
    expected, statuses = build(args)
    output = pathlib.Path(args.output).resolve()
    stream = output / "page-proof-status.ndjson"
    expected["page_status_sha256"] = whole_image.sha256_file(stream)
    actual = load(output / "page-proof-certificate.json", "page proof certificate")
    if actual != expected or list(whole_image.lines(stream)) != statuses:
        fail("page proof certificate differs from exact inputs and KVM evidence")
    return actual


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("generate", "verify"))
    for name in ("batch", "inventory", "vmlinux", "bzimage", "initramfs",
                 "semantics", "result", "expected-parent", "expected-kernel", "output"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--objdump", default="/usr/bin/objdump")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        value = generate(args) if args.command == "generate" else verify(args)
    except (OSError, ProofError, whole_image.WholeImageError,
            whole_image_pages.PageError) as error:
        print(f"whole-image-page-proof: {error}", file=sys.stderr)
        return 2
    counts = value["counts"]
    print("WHOLE_IMAGE_PAGE_PROOF "
          f"pages_proved={counts['page_proofs_proved']} "
          f"pages_required={counts['page_proofs_required']} "
          f"page_bytes_proved={counts['page_bytes_proved']} "
          f"page_bytes_required={counts['page_bytes_required']} "
          f"fragment_bytes_proved={counts['fragment_bytes_proved']} "
          "execution_proof_complete=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
