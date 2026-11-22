"""Explicit host source-pair controls. No image, guest or pipeline calls."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from verifier.tools.componentizer.effects.obligations import Reports, compare_obligations, run, verdict_obligation
from verifier.tools.componentizer.effects.test_complete_source import SOURCE

# Keep the original fixture's algorithm, but expose ordinary C ABI functions
# and the reader's existing Linux-source annotations. Static optimized helpers
# use fastcc, which intentionally fails the stock primitive signature contract.
PROTOCOL = SOURCE.replace("__attribute__((noinline)) static void", "__attribute__((noinline)) void")
PROTOCOL = PROTOCOL.replace("__attribute__((noinline)) void spin_lock", "__attribute__((noinline, btf_decl_tag(\"context_acquire:l\"))) void spin_lock")
PROTOCOL = PROTOCOL.replace("__attribute__((noinline)) void spin_unlock", "__attribute__((noinline, btf_decl_tag(\"context_release:l\"))) void spin_unlock")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reader", required=True, type=Path)
    parser.add_argument("--checker", required=True, type=Path)
    parser.add_argument("--work", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=False)
    sources = {
        "same": "unsigned a,b; unsigned entry(unsigned x) { a=x; return x; }",
        "changed": "unsigned a,b; unsigned entry(unsigned x) { a=x+1; return x; }",
        "disjoint": "unsigned a,b; unsigned entry(unsigned x) { b=x; return x; }",
        "cross_read": "unsigned a,b; unsigned entry(unsigned x) { b=a+x; return x; }",
        "range7": "unsigned a; unsigned entry(unsigned x) { a=x&7; return x; }",
        "range3": "unsigned a; unsigned entry(unsigned x) { a=x&3; return x; }",
        "unknown": "extern void opaque(void); unsigned entry(unsigned x) { opaque(); return x; }",
        "invalid_protocol": SOURCE,
        "protocol": PROTOCOL,
        "no_rcu": PROTOCOL.replace(" rcu_read_lock();", "").replace(" rcu_read_unlock();", ""),
        "other_lock": PROTOCOL.replace("spin_lock(&s->lock);", "spin_lock(&s->other_lock);")
                            .replace("spin_unlock(&s->lock);", "spin_unlock(&s->other_lock);"),
        "no_ref": PROTOCOL.replace(" refcount_inc(&s->refs);", ""),
    }

    def compile_source(item):
        name, source = item
        path = work / (name + ".c")
        path.write_text(source)
        command = ["clang-18", "-O1", "-g", "-fno-inline", "-fno-discard-value-names",
                   "-emit-llvm", "-c", str(path), "-o", str(work / (name + ".bc"))]
        result = subprocess.run(command, capture_output=True, text=True)
        (out / (name + "-compile.json")).write_text(json.dumps(dict(argv=command, rc=result.returncode,
                   stdout=result.stdout, stderr=result.stderr), indent=2) + "\n")
        (out / (name + ".c.gz")).write_bytes(gzip.compress(source.encode()))
        assert result.returncode == 0, result.stderr

    with ThreadPoolExecutor() as pool:
        list(pool.map(compile_source, sources.items()))
    reports = Reports(args.reader, args.checker, out, work)
    cache = {name: reports.source(dict(ir=name + ".bc", function="entry"))[0] for name in sources}
    cases = [
        ("identity", "same", "same", (), ("discharged", "discharged", "open")),
        ("changed-shared-value", "same", "changed", (), ("open", "discharged", "open")),
        ("commuting-globals", "same", "disjoint", (), ("discharged", "discharged", "open")),
        ("cross-read-conflict", "same", "cross_read", (), ("open", "discharged", "open")),
        ("contained-range-is-not-equality", "range7", "range3", (), ("open", "discharged", "open")),
        ("declared-owned", "same", "changed", tuple(event["address"] for definition in cache["changed"]["definitions"].values()
              for block in definition["blocks"] for event in block["events"] if event.get("kind") == "write"),
         ("discharged", "discharged", "discharged")),
        ("unknown-self", "unknown", "unknown", (), ("open", "open", "open")),
        ("invalid-primitive-self", "invalid_protocol", "invalid_protocol", (), ("open", "open", "open")),
        ("unchanged-sync", "protocol", "protocol", (), ("discharged", "discharged", "open")),
        ("removed-rcu", "protocol", "no_rcu", (), ("open", "open", "open")),
        ("changed-lock-object", "protocol", "other_lock", (), ("open", "open", "open")),
        ("removed-reference", "protocol", "no_ref", (), ("open", "open", "open")),
    ]
    rows = []
    for name, old, new, owned, expected in cases:
        # Even a permissive legacy result cannot discharge the new criteria.
        result = compare_obligations(cache[old], cache[new], dict(allowed=True, checkable=True), owned)
        actual = tuple(result[key]["status"] for key in ("shared_effects", "synchronization", "rollback_state"))
        (out / (name + ".json")).write_text(json.dumps(result, indent=2) + "\n")
        assert actual == expected, (name, expected, actual, cache[old].get("unresolved"), cache[new].get("unresolved"))
        rows.append(dict(case=name, result="pass", detail="/".join(actual)))
    # Exercise real IR capture + both existing C++ comparisons, all resident
    # predecessors, per-member failures, and independent version aggregation.
    def pair(old, new):
        return dict(function="entry", old=[dict(ir=name + ".bc", function="entry") for name in old],
                    new=dict(ir=new + ".bc", function="entry"))
    config = dict(versions=[dict(id="all-predecessors", require_verified=False,
                   members=[pair(["disjoint", "same"], "changed")]),
                 dict(id="missing-input", members=[dict(function="entry")]),
                 dict(id="independent-identity", require_verified=False, members=[pair(["same"], "same")]),
                 dict(id="contained-only", require_verified=False, members=[pair(["range7"], "range3")])])
    aggregate = run(config, base=work, out=out / "aggregate", reader=args.reader, checker=args.checker)
    assert [row["obligations"]["shared_effects"]["status"] for row in aggregate["versions"]] == ["open", "open", "discharged", "open"]
    assert len(aggregate["versions"][0]["members"][0]["comparisons"]) == 2
    rows.append(dict(case="real-comparator-and-all-predecessors", result="pass", detail="independent open/discharged rows"))
    legacy = json.loads((out / "aggregate/version-3/comparison-0-0.json").read_text())["full"]
    assert legacy["allowed"] is True and legacy["checked_write_ranges"] == 1, legacy
    rows.append(dict(case="legacy-range-allowed-remains-open", result="pass", detail="real C++ containment is not effect equality or rollback acceptance"))
    verdict_path = out / "verdicts.csv"
    with verdict_path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["id", "tier", "verify_rc", "execution_tier", "proof_skipped"])
        writer.writeheader()
        writer.writerows([dict(id="verified", tier="verified", verify_rc="0"),
                          dict(id="receipt-only", tier="verified", verify_rc="0", execution_tier="trusted", proof_skipped="1")])
    for identifier, expected in (("verified", "discharged"), ("receipt-only", "open"), ("missing", "open")):
        verdict = verdict_obligation(dict(verdict=dict(csv="verdicts.csv", where=dict(id=identifier), field="tier")), out)
        assert verdict["status"] == expected, verdict
        rows.append(dict(case="verdict-" + identifier, result="pass", detail=verdict["reason"]))
    # The CLI remains report-only with an open input, returning success rather
    # than a publication/admission decision. It can read committed IR by Git.
    cli_config = out / "cli-config.json"
    cli_config.write_text(json.dumps(dict(versions=[config["versions"][1], dict(id="git-fixture-only",
        require_verified=False, members=[dict(function="selected_read", old=[dict(function="selected_read", git=dict(
            ref="HEAD", path="experiments/usecases/uc1-specialized/codegen/e2-whole-chain/chain.ll"))], new=dict(
                function="selected_read", git=dict(ref="HEAD", path="experiments/usecases/uc1-specialized/codegen/e2-whole-chain/chain.ll")))])])) + "\n")
    command = [sys.executable, "-m", "verifier.tools.componentizer.effects.obligations", "--config", str(cli_config),
               "--reader", str(args.reader.resolve()), "--checker", str(args.checker.resolve()), "--out", str(out / "cli")]
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    (out / "cli.json").write_text(json.dumps(dict(argv=command, rc=result.returncode, stdout=result.stdout, stderr=result.stderr), indent=2) + "\n")
    assert result.returncode == 0, result.stderr
    cli_report = json.loads((out / "cli/run-0/report.json").read_text())
    assert cli_report["report_only"] is True
    assert cli_report["versions"][1]["members"][0]["comparisons"], cli_report
    rows.append(dict(case="report-only-cli-and-committed-fixture", result="pass", detail="exit0 with open; Git IR analyzed"))
    with (out / "results.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["case", "result", "detail"])
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(dict(host_controls=len(rows), result="pass", output=str(out))))


if __name__ == "__main__":
    main()
