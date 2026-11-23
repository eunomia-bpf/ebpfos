"""Manual changed-version obligations. Reports only; never admits or publishes.

Uses the existing source reader, SourceBatches captures and C++ comparator.
No LLVM IR is interpreted here. Unknown evidence stays open independently
for each obligation and each co-running predecessor.
"""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from verifier.runtime.link.compatibility_batch import SourceBatches
from verifier.tools.componentizer.effects.contract import compare

PREMISES = {
    "shared_effects": ["PaperClaims.claim_2_scope_system.footprint", "PaperClaims.claim_3_shared_only.footprint"],
    "synchronization": ["PaperClaims.claim_1_configuration.history", "PaperClaims.claim_4_atomic_rollback.history"],
    "rollback_state": ["component/environment old-state acceptance contract (trusted boundary)"],
    "verified_policy": ["component/verifier contract (trusted boundary)"],
}
ASSUMPTIONS = [
    "Source/debug extraction and stable source-to-object bindings are faithful.",
    "Inputs, aliases, lifetimes and stock Linux primitive contracts hold.",
    "Entry return changes are private results in the reader's shared-state mode, not functional refinement.",
]


def obligation(status, reason, name, **details):
    return dict(status=status, reason=reason, premises=PREMISES[name], **details)


def events(report):
    return [event for definition in report.get("definitions", {}).values()
            for block in definition.get("blocks", []) for event in block.get("events", [])]


def ordinary(event):
    return (event.get("kind") in ("read", "write") and not event.get("volatile")
            and event.get("order", "").startswith("0:scope="))


def interface(report):
    root = report.get("definitions", {}).get("$entry", {})
    return (report.get("target"), report.get("data_layout"),
            {key: value for key, value in root.items() if key != "blocks"})


def accesses(report):
    reads, writes = set(), set()
    for event in events(report):
        if not ordinary(event):
            return None
        address = event.get("address")
        if not isinstance(address, str):
            return None
        (reads if event["kind"] == "read" else writes).add(address)
    return reads, writes


def commuting_globals(old, new):
    """Disjoint ordinary scalar GLOBAL footprints only; never assume args disjoint."""
    sides = [accesses(report) for report in (old, new)]
    if interface(old) != interface(new) or any(side is None for side in sides):
        return False
    names = []
    for report, (reads, writes) in zip((old, new), sides):
        globals_ = {f"global({name}:{value['source']})": name
                    for name, value in report.get("global_storage", {}).items() if "source" in value}
        if not (reads | writes) <= globals_.keys():
            return False
        if any(not (str(event.get("type", "")).startswith("i") and str(event["type"])[1:].isdigit())
               for event in events(report)):
            return False
        names.append(({globals_[a] for a in reads}, {globals_[a] for a in writes}))
    common = old.get("global_storage", {}).keys() & new.get("global_storage", {}).keys()
    if any(old["global_storage"][name] != new["global_storage"][name] for name in common):
        return False
    (read_a, write_a), (read_b, write_b) = names
    return not (write_a & (read_b | write_b) or write_b & (read_a | write_a))


def compare_obligations(old, new, differential, owned_addresses=()):
    """Only discharge the supported source abstraction; containment is NOT equality."""
    complete = old.get("complete") is True and new.get("complete") is True
    equal = complete and old == new
    owned = set(owned_addresses)
    data = accesses(new) if complete else None
    own_only = interface(old) == interface(new) and data is not None and data[1] <= owned and data[0] <= owned | {
        event.get("address") for event in events(old) if event.get("kind") == "read"}
    commute = complete and commuting_globals(old, new)
    effects = obligation("discharged" if equal or own_only or commute else "open",
                         "identical_complete_shared_effects" if equal else
                         "writes_confined_to_declared_owned_data" if own_only else
                         "disjoint_scalar_global_effects_commute" if commute else
                         "shared_effect_equivalence_commutation_or_ownership_unproved", "shared_effects")
    if own_only and owned:
        effects["assumptions"] = ["Declared owned addresses are private live nonaliased storage for this scope."]
    # Containment and equal protocol names are insufficient: changed data can
    # affect a future lock/RCU/reference path. Only full identity discharges
    # a nonempty protocol here. The legacy comparator remains diagnostic.
    synchronization = equal
    # No protocols/calls/RMW/volatile accesses in either complete graph is
    # vacuous preservation, even when ordinary data effects differ.
    no_protocols = complete and all(ordinary(event) for report in (old, new) for event in events(report))
    sync = obligation("discharged" if synchronization or no_protocols else "open",
                      "complete_protocol_cfg_objects_order_and_dependencies_kept" if synchronization else
                      "no_synchronization_in_complete_source_graphs" if no_protocols else
                      "synchronization_or_its_dependencies_changed_or_unresolved", "synchronization")
    # This proves unchanged SHARED state only. Old write ranges are not a
    # proof of the old version's accepted-state invariant.
    state = obligation("discharged" if own_only else "open",
                       "no_writes_to_shared_state_under_declared_ownership" if own_only else
                       "old_acceptance_not_inferred_from_write_envelopes_or_commutation", "rollback_state")
    if own_only and owned:
        state["assumptions"] = effects.get("assumptions", [])
    return dict(shared_effects=effects, synchronization=sync, rollback_state=state)


def verdict_obligation(version, base):
    name = "verified_policy"
    if not version.get("require_verified", True):
        return obligation("discharged", "scope_does_not_require_verified_code", name)
    evidence = version.get("verdict")
    if not evidence:
        return obligation("open", "changed_version_verifier_record_unavailable", name)
    try:
        path = base / evidence["csv"]
        with path.open(newline="") as stream:
            rows = [row for row in csv.DictReader(stream)
                    if all(row.get(key) == str(value) for key, value in evidence.get("where", {}).items())]
    except (OSError, ValueError, KeyError) as error:
        return obligation("open", "verifier_record_unavailable", name, detail=str(error))
    field = evidence.get("field", "published_verified")
    if not rows:
        return obligation("open", "no_matching_changed_version_verifier_record", name, evidence=str(path))
    def verified(row):
        if row.get("proof_skipped", "").lower() in ("1", "true", "yes"):
            return False
        if row.get("execution_tier") and row["execution_tier"] != "verified":
            return False
        if field in ("tier", "receipt_tier", "export_tier") and "verify_rc" not in row:
            return False
        return (row.get(field, "").lower() in ("1", "true", "verified")
                and all(row.get(key, "0") in ("", "0") for key in ("verify_rc", "verified_error")))
    passed = all(verified(row) for row in rows)
    return obligation("discharged" if passed else "open",
                      "published_changed_version_verified_results" if passed else
                      "selected_record_is_not_an_executed_verified_verdict", name,
                      evidence=str(path), field=field, records=rows)


class Reports:
    def __init__(self, reader, checker, out, base):
        self.out, self.base, self.checker = out, base, checker
        self.batch = SourceBatches(reader, out / "sources", shared=True,
                                   linux_primitives=True, differential=False)
        self.git_inputs = {}

    def source(self, item):
        source = dict(item)
        if "git" in source:
            ref = source["git"].get("ref", "HEAD")
            path = source["git"]["path"]
            key = ref, path
            if key not in self.git_inputs:
                result = subprocess.run(["git", "-C", str(ROOT), "show", f"{ref}:{path}"],
                                        capture_output=True, check=True)
                data = gzip.decompress(result.stdout) if path.endswith(".gz") else result.stdout
                captured = self.out / f"git-input-{len(self.git_inputs)}.bc"
                captured.write_bytes(data)
                self.git_inputs[key] = captured
            source["ir"] = str(self.git_inputs[key])
        report = self.batch.derive(source, self.base)
        if report is None:
            raise ValueError("existing source reader could not resolve this input; see commands.json.gz")
        key = (self.base / source["ir"]).resolve(), source["function"]
        ir = gzip.decompress(self.batch.captured_sources[key].read_bytes())
        differential = dict(format=2, comparison="differential-shared-state", function=source["function"],
                            linux_primitives=True, ir=base64.b64encode(ir).decode("ascii"))
        return report, differential

    def member(self, member, index):
        results, failures = [], []
        original = member.get("old", [])
        if not original or not member.get("new"):
            failures.append(member.get("unavailable", "old/new committed IR pair is unavailable"))
        for old_index, old_source in enumerate(original):
            try:
                old, old_ir = self.source(old_source)
                new, new_ir = self.source(member["new"])
                differential = compare(old_ir, new_ir, binary=self.checker)
                # Keep the legacy comparison as diagnostics, not an admission.
                full = compare(old, new, binary=self.checker)
                evidence = self.out / f"comparison-{index}-{old_index}.json"
                evidence.write_text(json.dumps(dict(differential=differential, full=full), indent=2) + "\n")
                result = compare_obligations(old, new, differential, member.get("owned_addresses", []))
                results.append(dict(old=old_source, obligations=result, evidence=str(evidence),
                                    unresolved_old=old.get("unresolved", []), unresolved_new=new.get("unresolved", [])))
            except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
                failures.append(str(error))
        obligations = {}
        for name in ("shared_effects", "synchronization", "rollback_state"):
            unresolved = next((row["obligations"][name] for row in results
                               if row["obligations"][name]["status"] == "open"), None)
            obligations[name] = (obligation("open", "source_pair_or_analysis_unavailable", name, detail=failures)
                                 if failures or not results else unresolved or results[0]["obligations"][name])
        return dict(function=member.get("function", ""), obligations=obligations, comparisons=results, failures=failures)


def version_report(version, index, *, base, out, reader, checker):
    destination = out / f"version-{index}"
    destination.mkdir()
    reports = Reports(reader, checker, destination, base)
    members = [reports.member(member, number) for number, member in enumerate(version.get("members", []))]
    obligations = {}
    for name in ("shared_effects", "synchronization", "rollback_state"):
        unresolved = next((member["obligations"][name] for member in members
                           if member["obligations"][name]["status"] == "open"), None)
        obligations[name] = (obligation("open", "changed_function_list_unavailable", name) if not members else
                             unresolved or members[0]["obligations"][name])
    obligations["verified_policy"] = verdict_obligation(version, base)
    result = dict(id=version["id"], scope=version.get("scope"), obligations=obligations, members=members,
                  assumptions=ASSUMPTIONS + ["The manifest lists every changed function and every co-running predecessor."])
    (destination / "report.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def run(config, *, base, out, reader, checker, workers=None):
    """No verdict changes exit status, no aggregate admission decision exists."""
    out.mkdir(parents=True, exist_ok=True)
    versions = config.get("versions", [])
    with ThreadPoolExecutor(max_workers=workers or os.cpu_count() or 1) as pool:
        reports = list(pool.map(lambda item: version_report(item[1], item[0], base=base, out=out,
                                                          reader=reader, checker=checker), enumerate(versions)))
    result = dict(report_only=True, versions=reports,
                  boundary="Source-effect abstractions and published verdict records, not a C/JIT/concurrency proof or admission.")
    (out / "report.json").write_text(json.dumps(result, indent=2) + "\n")
    with (out / "obligations.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["version", "obligation", "status", "reason", "premises"])
        writer.writeheader()
        for report in reports:
            for name, value in report["obligations"].items():
                writer.writerow(dict(version=report["id"], obligation=name, status=value["status"],
                                     reason=value["reason"], premises=";".join(value["premises"])))
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--config", type=Path)
    inputs.add_argument("--package", type=Path, help="Existing package directory, files.json or package description")
    parser.add_argument("--state", type=Path, help="Current image binding-state snapshot; report only")
    parser.add_argument("--reader", type=Path)
    parser.add_argument("--checker", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--workers", type=int)
    parser.add_argument("--dry-run", action="store_true", help="show report inputs, creating no report")
    args = parser.parse_args(argv)
    config = json.loads(args.config.read_text()) if args.config else {}
    if args.config and not any(key in config for key in ("binding_reports", "site_review")) and (not args.reader or not args.checker):
        parser.error("--config requires --reader and --checker")
    if args.package and not args.state:
        parser.error("--package requires --state")
    if args.dry_run:
        print(json.dumps(dict(report_only=True, config=str(args.config), package=str(args.package),
                              out=str(args.out), inputs=config, guest=False, build=False)))
        return 0
    args.out.mkdir(parents=True, exist_ok=True)
    number = 0
    while True:
        destination = args.out / f"run-{number}"
        try:
            destination.mkdir()
            break
        except FileExistsError:
            number += 1
    if args.package:
        from verifier.tools.componentizer.effects.loader import run as loader_report
        result = loader_report(args.package, args.state, out=destination,
                               reader=args.reader, checker=args.checker, workers=args.workers)
    elif "site_review" in config:
        from verifier.tools.componentizer.effects.sites import review, self_census, write_review, fix_note_deltas, fix_note_totals, finding_causes, termination_evidence, read
        spec = config["site_review"]
        base = args.config.resolve().parent
        contracts = json.loads((base / spec["contracts"]).read_text()) if spec.get("contracts") else {}
        replays = [dict(root=base/replay['root'],deliveries=read(base/replay['deliveries'])) for replay in spec.get('replays',[])]
        result = (self_census(base / spec["root"]) if spec.get("self_census")
                  else review(base / spec["root"], contracts, spec.get("deliveries"),replays))
        if spec.get("fix_pairs"):
            result['fix_note_deltas'] = fix_note_deltas(result, base / spec['fix_pairs'], Path('kernel').resolve(),
                base / spec['projections'] if spec.get('projections') else None)
            result['fix_note_totals'] = fix_note_totals(result['fix_note_deltas'])
            if spec.get('selection'):
                result['retained_half_records'] = read(base/spec['selection'])['retained_selection']['halves']
        if spec.get('previous_review'):
            result['finding_causes'] = finding_causes(result, read(base / spec['previous_review']))
        if spec.get('termination_records'):
            result['termination_evidence'] = termination_evidence(spec['termination_records'], base / spec['root'], destination)
        write_review(destination, result)
    elif "binding_reports" in config:
        from verifier.tools.componentizer.effects.receipts import batch
        (destination / "config.json").write_text(json.dumps(config, indent=2) + "\n")
        result = batch(config, args.config.resolve().parent, destination, args.workers)
        (destination / "report.json").write_text(json.dumps(result, indent=2) + "\n")
    else:
        (destination / "config.json").write_text(json.dumps(config, indent=2) + "\n")
        result = run(config, base=args.config.resolve().parent, out=destination,
                     reader=args.reader.resolve(), checker=args.checker.resolve(), workers=args.workers)
    print(json.dumps(dict(report_only=True, output=str(destination), versions=len(result["versions"]))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
