# Analysis and handoff to U, V, P and WK

The hedge remains **290/827 known admitted bodies versus 151 proof control**:
zero gains/losses. Of 778 compiled originals, 345 reject and 143 remain
unexamined; 49 do not compile. All 827 before statuses reproduce. These are
independent body verdicts, not an admitted scheduler object or source execution.
[Counts](counts.csv), [every original](functions.csv).

Main raw `results/proto-sched-record-array-checks-20261016-01/` retains the
778-unit scan and two matched KVM groups. Three changed originals affect
53 linked roots. Each form retains one scheduler ABI preparation failure;
52 per form get 104 fresh load attempts. Of those, 26 reach the verifier and
78 retain libbpf import failures. No affected complete program admits.
The proof recipe and typed entry contracts remain as previously recorded;
these frozen counts do not measure a gain for WK's newer compiler/image.
[Scope](scope.csv), [loads](loads.csv), [named checks](named-checks.csv).

## Compiler shape and source result

The earlier selector covers small ordinary loads/stores. This pass adds
larger fixed arrays and lowered/atomic memory uses. At each actual memory
instruction, select a constant element address on each valid switch arm;
the default takes the retained error edge. Clone the original operation,
join a scalar result if needed, then continue after it. One copy executes
per valid access. An exact embedded 64-bit word also gets an original
`word_index != 0` failure check, then a zero word index on the valid path.
Keep barriers, widths, alignment, volatility, atomicity, instruction bytes,
register constraints and metadata. No state is saved or work repeated.
[Pass](check.cpp), [eight sites](sites.csv).

Run selection before the previous operand checks, so a NULL check cannot
consume the old variable address first. Integer interfaces retain −ERANGE;
others retain the diagnostic terminal operation. Neither policy establishes
Linux cleanup/completion or failure absence under a workload. Source layout
creates no pointer trust, lifetime or write permission. Stack storage,
unknown extents, multiple array indices and used aggregate results are
excluded. The 128-element compiler coverage ceiling changes no verifier budget.

Eight selections plus three bitmap-word guards produce 808 access copies:
four uses in `cpupri_set`, two in `rq_offline_rt`, and two stores in
`cpupri_init`. CPUpri records have 16-byte stride, mask offset 8 and count
offset 0. `cpupri_set` passes its variable-offset failure and next refuses
`pointer store: field authority missing for func#1 type=49995 off=40 size=8`:
the mask word in record 2. Six writer diagnostics derive **zero new rows**;
loading tables remain identical. Do not install a guessed declaration.
`cpupri_init` reaches a stored value that is not a BTF pointer;
`rq_offline_rt` retains its non-writable-destination failure.
[Changed bodies](changed-bodies.csv), [writer summary](writer-summary.csv).

Root sizes grow 83→3769 slots for `cpupri_set`, 62→809 for `cpupri_init`,
and 73→2021 for `rq_offline_rt`. Complete root instructions include all local
blocks. Later verifier complexity and full-body timing remain unmeasured:
checking stops at the retained safety obligations.
[Code](code.csv), [complete instruction index](instructions.csv).

## Per-call selection cost

Cost raw `results/proto-sched-record-array-cost-20261016-01/` uses a separate
read-only fixture: 101 records, 16-byte stride, 8-byte value field. Indices
0/50/100 hold distinct values 1/51/101; other records are zero. A bounded
worker and identical twin have checked `arg:max:100`; the checked worker
accepts any index and retains constant access selection. The comparator uses
bounded variable indexing. This prices the selection shape on ordinary map
storage, not Linux atomic instructions or kernel-object access.

Three loaded copies pass 69 program admissions, three invalid-bound caller
refusals, nine value results and six error results. Every timed caller also
checks its expected value and accumulated sum. All 3402 windows and
1,959,552 timed calls complete, with rotating order and 128/1024 calls per
window. The invalid caller refuses `scalar exceeds declared global maximum 100`.
[Checks](cost-checks.csv), [refusals](cost-negative-controls.csv), [counts](cost-counts.csv).

| Index | Checked minus bounded, paired medians | BPF-identical control difference |
|---|---:|---:|
| 0 | 1.172–2.725 ns | −0.313..+0.313 ns |
| 50 | 1.484–2.109 ns | −0.625..+0.303 ns |
| 100 | 3.289–4.238 ns | 0..+0.605 ns |

Checked medians are 4.063–6.797 ns versus bounded 2.139–2.891 ns. The CSVs
retain p95/p99 and outliers. These are call-window averages, not individual
call tails or additive prices for all 290 bodies. Earlier guard/budget/PELT
measurements keep their separate scopes. [Windows](cost-samples.csv),
[summary](cost-summary.csv), [paired costs](cost-paired.csv), [other costs](cost-scope.csv).

The worker grows 7→508 BPF slots, 45→3208 JIT bytes and 13→515 static x86
instructions, without helpers or BPF stack accesses. A valid call traverses
one switch path and one load, not all 515 instructions. One complete
caller/worker path per form is extracted; all 18 caller variants retain exact
worker comparisons. [Code](cost-code.csv), [JIT](cost-jit-instructions.csv),
[BPF](cost-bpf-instructions.csv), [identities](cost-code-identity.csv).

## Controls and limits

An initial host scan also selected 28 previously measured small scalar-array
bodies. Preserve its 31 changed units; narrow the pass, rebuild, rerun all
17 host controls and rescan all 778 before KVM. Controls cover atomic and
volatile properties, aggregate results, escaped addresses, word extents,
multiple uses, excluded storage and repeat identity. [Controls](controls.csv).

The first component-marked cost object refuses the shared table's exclusive
lease at its next program, with zero processed instructions there and no
timing windows. The final fixture uses ordinary sleepable syscall programs;
all bound checks remain active. Main source flags/tables stay unchanged.
A retry's occupied guest directory is preserved. An initial all-ones cost
run could hide wrong-element selection; its full guest and inputs remain
raw, while final costs use the distinct values above. No failed/weak setup
supplies final cost credit. [Attempts](cost-attempts.csv).

Use WK062409Z/compiler `fab7fa73a013e09e6e5a2b7946fb80e998873686`, LLVM 18.1.3/BPFv4,
image `4523b5a21be188f8e51102bd6ed6881672ccde8c428040a72018b97042efd21a`,
BTF `30e391a06231dfe5bf6ee46aaaea9f0346027cc45f8e614d5f73120bdc3442bb`.
The retained image has approved generic type/argument rules and its historical
2048-function cap; source objects have at most 58 functions, below upstream
256. Main checking retains limit 1,000,000, maximum 2751, no truncated logs;
cost checking retains that limit. No product, checker, JIT or budget change.
[Verification scope](verification-scope.csv), [cost limits](cost-verifier-limits.csv).

U gets the missing source-write extraction: masks at 8+16*n (8 bytes), counts
at 16*n (4 bytes), n=0..100, preserving padding. V gets the stored-pointer
and writable-destination obligations. P needs no new checker rule. WK gets
two frozen diagnostic advances, zero admissions. The full 827-body verdict
and aggregate cost remain incomplete. Canonical inputs/borrowed builds stay
in place; both runs create zero own `.build` trees.


After analysis and CSV push `2e164d1ec`, both completed raw trees were
retired (7,937 files; 978,735,104 allocated bytes). Source and extracts
remain. [Removed paths and reader checks](retirement.md).
