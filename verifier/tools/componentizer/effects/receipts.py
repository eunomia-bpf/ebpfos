"""Read retained evidence for obligations.py; historical reports, never admission.

A transaction receipt proves a transaction, not all four model histories.
Keep the individually supported premises even when the whole obligation is open.
Selections and package/cohort correspondence are explicit reviewed inputs.
"""
import csv
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def records(spec, base):
    path = (base / spec["csv"]).resolve()
    with path.open(newline="") as stream:
        return [dict(row, evidence_file=str(path), evidence_line=str(line))
                for line, row in enumerate(csv.DictReader(stream), 2)
                if all(row.get(key) == str(value) for key, value in spec.get("where", {}).items())]


def part(status, reason, rows=()):
    return dict(status=status, reason=reason,
                evidence=[dict(file=r["evidence_file"], line=int(r["evidence_line"])) for r in rows])


def successful(row):
    return (row.get("publication_error") == "0" and row.get("restoration_error") == "0"
            and row.get("linked_entries", "").isdigit() and int(row["linked_entries"]) > 0
            and row.get("restored_entries") == row["linked_entries"])


def review(package, state, answer, base):
    """Refine only the selected historical package; no live freshness assertion."""
    request = state["retained_review"]
    config_path = (base / request["config"]).resolve()
    config = json.loads(config_path.read_text())["versions"][package["id"]]
    kinds, related, errors = {}, [], []
    for spec in config.get("records", []):
        try:
            rows = records(spec, config_path.parent)
            if not rows:
                errors.append(f"selection has no rows: {spec['csv']} {spec.get('where', {})}")
            if spec.get("relation") == "same_package":
                kinds.setdefault(spec["kind"], []).extend(rows)
            else:
                related.append(dict(kind=spec["kind"], correspondence=spec["correspondence"], rows=rows))
        except (OSError, ValueError, KeyError) as error:
            errors.append(str(error))
    obligations = answer["obligations"]
    for name, value in obligations.items():
        missing = config["missing_records"][name]
        value.update(status="open", reason="; ".join(missing + errors), missing_records=missing,
                     parts={}, assessment="retained package/cohort; no current publication authorization")
    scoped = kinds.get("scoped", [])
    global_ = kinds.get("entry_link", [])
    transactions = scoped + global_
    good = [r for r in transactions if successful(r)]
    entry_count = len(package.get("producer_entries", []))
    complete_entries = (entry_count > 0 and not package.get("package_diagnostics")
                        and not any(r.get("table_only") for r in package["producer_entries"])
                        and bool(good) and len(good) == len(transactions) and all(
                            int(r["linked_entries"]) == entry_count for r in good))
    # A declared package is the coverage domain. Unrelated image entries are
    # unchanged by the recorded binding transaction, under its Linux contract.
    if complete_entries and not errors:
        value = obligations["availability"]
        value.update(status="discharged", missing_records=[],
                     reason="every declared package entry published and restored with a loaded provider; "
                            "the binding protocol retains the previous runnable target until replacement; "
                            "conditional on the recorded kernel and a well-formed original image")
    for name in ("availability", "rollback"):
        obligations[name]["parts"]["publication_and_restoration"] = part(
            "discharged" if complete_entries else "open",
            "matching nonempty entry counts and zero publication/restoration errors" if complete_entries
            else "a matching completed package transaction is required", good)
    if scoped:
        # These are scoped kernel_rule transactions, not global text pokes.
        obligations["operation_boundary"]["parts"]["task_boundary_selection"] = part(
            "discharged" if complete_entries else "open",
            "successful cgroup rule transaction; recorded kernel rule_tasks_plt updates task binding "
            "at return to user mode and retains the previous task decision", good)
        obligations["rollback"]["parts"]["inverse_binding"] = part(
            "discharged" if complete_entries else "open",
            "kernel_rule detach removes this rule; original image binding remains the fallback; "
            "this path uses a retained decision, not an entry-link inverse journal", good)
    if global_:
        obligations["operation_boundary"]["parts"]["quiescent_text_publication"] = part(
            "discharged" if complete_entries else "open",
            "successful entry-link publication/restoration invokes the recorded kernel's "
            "stop_machine text-poke transaction with per-CPU instruction synchronization; "
            "logical-operation and queued-work quiescence are separate", good)
        obligations["rollback"]["parts"]["saved_inverse_binding"] = part(
            "discharged" if complete_entries else "open",
            "entry_prepare retains original locations/programs before entry_switch; successful detach "
            "applies the original slot; shared-state acceptance is separate", good)
    if good:
        for name in ("retirement", "unlink_order", "rollback"):
            obligations[name]["parts"]["provider_leases"] = part(
                "discharged", "recorded kernel holds program/generation references through link lifetime "
                "and keeps retired code through RCU/Tasks-RCU or the task binding release; "
                "escaping callbacks and complete dependency order remain separate", good)
    # A code verdict needs no global provider/work inventory. The requested
    # policy is an explicit input; a trusted-path label is never a proof.
    verdicts = kinds.get("normal_verdict", [])
    policy = config.get("policy")
    if verdicts and not errors:
        entries = {r["program"] for r in package.get("producer_entries", [])}
        covered = {r.get("function") for r in verdicts}
        if entries and entries <= covered:
            rejected = [r for r in verdicts if r.get("status") == "rejected"
                        and r.get("load_error", "").lstrip("-").isdigit() and int(r["load_error"]) < 0]
            accepted = all(r.get("status") == "verified" and r.get("load_error") == "0" for r in verdicts)
            if accepted or (rejected and policy == "verified"):
                obligations["verified_policy"].update(
                    status="refuted" if rejected else "discharged", missing_records=[],
                    reason="normal verifier rejects an entry required by the verified-scope contract" if rejected
                    else "normal verifier accepted every packaged entry, satisfying the code-verdict condition "
                         "for any scope that requests verified code; "
                         "trusted execution and functional/shared-state safety are separate")
            elif rejected:
                obligations["verified_policy"]["reason"] += (
                    "; normal code verdict is rejected; an actual verified-only scope policy is required "
                    "to refute the whole scope/verifier condition")
            obligations["verified_policy"]["parts"]["normal_code_verdict"] = part(
                "refuted" if rejected else "discharged" if accepted else "open",
                "executed normal BPF_PROG_LOAD records, independently of trusted publication labels", verdicts)
    elif policy == "trusted" and complete_entries and not errors:
        obligations["verified_policy"].update(status="discharged", missing_records=[],
            reason="recorded publication uses the publisher's default trusted-permitted scope; "
                   "the verified-code condition is vacuous for this request")
    reclaims = kinds.get("reclamation", [])
    if reclaims:
        obligations["retirement"]["parts"]["delayed_program_lookup"] = part(
            "discharged", "retained ID lookups record presence/ENOENT after the specified wait; "
            "neither result inventories all running frames or escaped callbacks", reclaims)
    for value in obligations.values():
        value["mechanism_basis"] = config.get("mechanism_basis", [])
        value["correspondence"] = config["correspondence"]
    answer.update(related_evidence=related, evidence_errors=errors,
                  scope_of_assessment=config["correspondence"], current_state_validated=False)
    return answer


def batch(config, base, out, workers=None):
    """Batch the existing two-input command over independent retained packages."""
    from verifier.tools.componentizer.effects.loader import run

    def one(item):
        return run(base / item["package"], base / item["state"], out=out / item["name"])

    with ThreadPoolExecutor(max_workers=workers or os.cpu_count() or 1) as pool:
        answers = list(pool.map(one, config["binding_reports"]))
    versions = [version for answer in answers for version in answer["versions"]]
    rows, summaries, parts = [], [], []
    for version in versions:
        counts = {key: 0 for key in ("discharged", "open", "refuted")}
        for name, value in version["obligations"].items():
            counts[value["status"]] += 1
            rows.append(dict(version=version["id"], obligation=name, status=value["status"], reason=value["reason"],
                             premises=";".join(value["premises"]),
                             missing_records=";".join(value.get("missing_records", [value["reason"]]))))
            for premise, evidence in value.get("parts", {}).items():
                parts.append(dict(version=version["id"], obligation=name, part=premise,
                                  status=evidence["status"], reason=evidence["reason"],
                                  evidence=json.dumps(evidence["evidence"])))
        summaries.append(dict(version=version["id"], **counts))
    for filename, table in (("results.csv", rows), ("version-summary.csv", summaries), ("parts.csv", parts)):
        if not table:
            continue
        with (out / filename).open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(table[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(table)
    return dict(report_only=True, versions=versions, boundary="Retained evidence review; no live authorization")
