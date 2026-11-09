"""Regenerate the current map; source locations are navigation, not proofs.

python3 verifier/correspondence.py --build-log PATH --write
"""
import argparse
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parent.parent
START = "<!-- SAFETY correspondence start -->"
END = "<!-- SAFETY correspondence end -->"

# The eight design guarantees, never a selected kernel-function cohort.
ROWS = [
    ("Version consistency", "Core/RuleSelection.lean", "guarantee_one",
     "The live rule/queue trace is also a fixed-choice trace, with identical events.",
     "WellFormed initial state; modeled Step enforces inheritance, boundaries and retained providers.",
     "kernel/kernel/ebpfos/kernel_rule.c", "ebpfos_rule_cache_resolve",
     "Cache/epoch mechanism exists. All logical operations, escaped callbacks, deferred work and native bodies still need a concrete trace bridge."),
    ("Per-scope refinement", "Core/Separation.lean", "per_scope_refinement",
     "Each scope projects to its isolated execution plus declared shared environment writes.",
     "ScopeCertificate.footprint and ScopeAdmitted at every step; WellFormed initial state.",
     "kernel/kernel/ebpfos/kernel_rule.c", "ebpfos_rule_cache_quiescent_inherit",
     "Scope selection exists; full source footprints and native caller/context obligations remain premises."),
    ("Cross-scope non-interference", "Core/Separation.lean", "local_noninterference",
     "A permitted command gives equal results and visible memory on equal visible input.",
     "Access regions scope command; equal heapView. Declared shared state remains observable.",
     "kernel/kernel/bpf/verifier.c", "check_component_field_authority",
     "The authority function is currently a return-0 stub. Type/authority alone proves neither peer invariants nor lifetime."),
    ("Switch linearizability", "Core/X86Switch.lean", "switch_linearizability",
     "Switch invocations/responses and calls refine an atomic specification.",
     "WellFormed modeled Step; drained FIFO stores, complete stopped participants, instruction synchronization and operation boundaries.",
     "kernel/arch/x86/kernel/text-poke-epoch.c", "smp_text_poke_quiescent_transaction",
     "stop_machine publication exists. IRQ stopping alone does not discharge sleeping/in-flight frames. Native, compiler/JIT and participant bridges remain."),
    ("Progress and rollback availability", "Core/EvolvingByteReturn.lean", "complete_return",
     "A retained return takes inverse-patch length plus 4 scheduled model steps; it preserves current decoded data, objects and tiers.",
     "Captured retained providers; fitting defaults/widths; global quiescence; released dependents; required entries runnable; fresh request.",
     "runtime/link/component_version.c", "rt_component_version_update_epoch",
     "No Linux wall-clock bound. Past I/O stays. Controller bounds need scheduling and boundary progress. Other results: Availability.controller_bound/rollback_available."),
    ("State-transfer correctness", "Core/Transfer.lean", "transfer_preserves_state",
     "new.decode(new.encode(old.decode(state))) equals old.decode(state).",
     "Representation.preserves is a supplied left-inverse law. Future behavior needs a separate ForwardSimulation.",
     "tools/componentizer/migrate/value_relayout.cpp", "permute",
     "Finite/in-place/native-pointer extensions exist. Arbitrary allocators, roots, loops, aliasing and generated machine execution remain open."),
    ("Compositionality", "Core/TwoVersion.lean", "two_version_composition",
     "Local own/peer preservation yields a common invariant, version consistency and all scope projections.",
     "Every co-running pair supplies LocalCertificates; initial accepted state, footprints and admissible publication. Effects requires identical bodies OR Independent commands, stronger than field-set inclusion.",
     "verifier/runtime/link/state_admission.c", "rt_state_families",
     "Restricted scalar admission moved to verifier and is disconnected. Trusted/native directed writer obligations remain assumptions (LocalTrust)."),
    ("End to end for the verified tier", "Core/Verified.lean", "verified_tier_end_to_end",
     "A supplied machine bridge transports safety, consistency, invariant and scope projections.",
     "ExecutionBridge.simulation and safeStep; initial memory safety; mixed evidence; initial invariant and WellFormed state.",
     "verifier/tools/componentizer/effects/scalar_certificate.h", "scalarCertificate",
     "Restricted scalar/field bridges exist. General Linux, KOperations, compiler/JIT, caller contracts and changed-source refinement remain open."),
]

def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()

def declaration(path, name):
    source = path.read_text()
    found = re.search(r"(?m)^(?:@\[[^\n]*\]\s*)?(?:theorem|lemma)\s+" + re.escape(name) + r"(?=\s|\{)", source)
    if not found:
        raise ValueError(f"missing theorem {path}:{name}")
    return source.count("\n", 0, found.start()) + 1

def location(path, symbol):
    p = ROOT / path
    if not p.exists():
        return f"{path} (absent)"
    text = p.read_text(errors="replace")
    match = re.search(r"\b" + re.escape(symbol) + r"\b", text)
    return f"{path}:{text.count(chr(10), 0, match.start()) + 1}" if match else f"{path} (symbol absent)"


def check_connections():
    rows = [
        ("Relative writes to scoped access", "Core/CallerContracts.lean", "relative_writes_give_access",
         "Faithful write extraction, original write visibility, and all read accesses visible. Type/field subset alone supplies no full scope certificate."),
        ("Verified body at a call", "Core/CallerContracts.lean", "call_rule",
         "Body correctness and caller preconditions are independent. Local argument checks leave incoming lifetime, synchronization/reference and context contracts open."),
        ("Unverified writer beside a verified reader", "Core/CallerContracts.lean", "reader_promotion_keeps_writer_rely",
         "Reader promotion leaves the writer's preservation obligation assumed."),
        ("Authority does not imply peer invariants", "Core/CallerContracts.lean", "permitted_write_can_break_reader",
         "A permitted field can receive a value violating the reader invariant."),
        ("Atomic data effect", "Core/DataKOperations.lean", "atomic_frame",
         "One indivisible RMW and defined word effects. Exact emitted code, registers, consumed flags and ordering remain open."),
        ("Compare-exchange data effect", "Core/DataKOperations.lean", "compare_exchange_frame",
         "Success/failure cases and outside-word frame. Actual instruction/proof-sequence decoding and flags remain open."),
        ("Bit-operation data output", "Core/DataKOperations.lean", "bit_carry_result",
         "Normalized register-form index and defined carry output. Signed memory-bank selection and other consumed flags remain open."),
        ("Forward bulk-copy simulation", "Core/DataKOperations.lean", "bulk_copy_refines_snapshot",
         "Disjoint source/destination ranges; concrete bounds, address wrap, DF, faults and instruction/loop correspondence remain open."),
    ]
    for title, file, name, premises in rows:
        line = declaration(ROOT / "formal" / file, name)
        yield f"| {title} | [{name}]({file}#L{line}) | {premises} |"

def render(build_log):
    files = [p for p in sorted((ROOT / "formal").rglob("*.lean")) if ".lake" not in p.parts]
    log = build_log.read_text(errors="replace") if build_log else ""
    built = "Build completed successfully" in log and not re.search(r"(?mi)^error:|error: build failed", log)
    status = "PASS (lake build --wfail)" if built else "UNCONFIRMED; inspect queued log"
    q = chr(96)
    lines = [START, "## Current correspondence (2026-11-09)", "",
        f"Generated by {q}python3 verifier/correspondence.py --build-log PATH --write{q}.",
        f"Observed parent: {q}{git('rev-parse', 'HEAD')}{q}; pinned kernel: {q}{git('rev-parse', 'HEAD:kernel')}{q}.",
        f"Lean build: **{status}**. Log: {q}{build_log}{q}.",
        f"Inventory: {len(files)} Lean source files. Build covers Replacement and its transitive imports; source inventory is broader than a build claim.",
        "Source locations are textual navigation evidence; symbol presence does not establish correspondence.",
        "", "| Guarantee | Current Lean statement and build | Premises | Current source location | Correspondence gap |",
        "|---|---|---|---|---|"]
    for title, file, name, claim, premises, code, symbol, gap in ROWS:
        number = declaration(ROOT / "formal" / file, name)
        link = f"[{name}]({file}#L{number})"
        lines.append(f"| {title} | {link}: {claim} {status}. | {premises} | {q}{location(code, symbol)}{q} | {gap} |")
    lines += ["", "### What changed after the 2026-11-04 deletion", "",
        "- check_component_field_authority and part of typed-store validation retain their names but return success without the former policy proof. A surviving call/name is insufficient evidence.",
        "- State/context admission, source effects, differential comparison and scalar/field certificate exporters moved under verifier; current pipeline callers do not enforce them.",
        "- Publication, code retention and migration mechanisms survive in places; deleted rejection branches removed admission premises. A surviving API is not a checked refinement.",
        "- The paper safety text still describes typed stores, differential effects and authority as active. That wording is stale; stock admission and historical examples cannot restore these obligations.",
        "- A fault-handled read (option A) proves no live object; B/C/D/E retain source/platform assumptions; F grants type authority, not field invariants.",
        "", "### Conditions that remain directed obligations", "",
        "A verified reader depends on every writer preserving its invariant, including trusted/native writers. LocalTrust.Checked (.preserves writer reader) is classified by the writer. A verified body depends on callers satisfying argument, lifetime, ownership and execution-context preconditions; an unverified caller can violate them.",
        "The unchanged-source argument supplies no relative guarantee for a changed version. Preserved synchronization/reference discipline and caller contracts are needed in addition to write footprints. Equal footprints prove neither equal values, functional refinement nor commuting effects.",
        "No standalone report admits a kernel function, changes its tier or supplies ExecutionBridge for Linux. This work stays disconnected.",
        "", "### Standalone checks and current corpus evidence", "",
        "The measured per-definition dispositions, paired-module method, unresolved classes and limits are generated in [verifier/analysis.md](../verifier/analysis.md); aggregate data are in [verifier/results.csv](../verifier/results.csv). They do not change admission or instantiate the general Linux ExecutionBridge.",
        "The C++ check algorithms are trusted implementations of partial model obligations; the Lean build does not prove those algorithms sound.",
        "", "| Local connection | Checked model theorem | Premises still needed for concrete code |",
        "|---|---|---|",
        *check_connections(),
        "", "### Exact proposed corrections for the coordinator", "",
        'For the affected design/paper claims: "Typed-store authority, global-function contracts and differential-effects checks are developed only in the disconnected top-level verifier; current pipeline admission does not discharge their obligations."',
        'For formal/design.md: "Each guarantee is proved for the stated operational model under its explicit premises; general Linux implementation correspondence and automatic discharge of all premises remain open."',
        "", "## Historical correspondence retained below", "",
        "The following pre-deletion rows are historical navigation/test references. Interpret their enforcement claims through the current table above; old paths and results are not current checks or new runs.",
        END, ""]
    return "\n".join(lines)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-log", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    table = render(args.build_log)
    if args.write:
        path = ROOT / "formal/mapping.md"
        original = path.read_text()
        if START in original:
            original = original[:original.index(START)] + original[original.index(END) + len(END):].lstrip("\n")
        heading, _, rest = original.partition("\n")
        path.write_text(heading + "\n\n" + table + "\n" + rest.lstrip("\n"))
    else:
        print(table)

if __name__ == "__main__":
    main()
