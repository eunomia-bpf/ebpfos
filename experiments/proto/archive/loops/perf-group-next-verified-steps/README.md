# Returning steps for the next perf event group

**Question.** Can the unchanged generic loop cut admit
`perf_event_groups_next`, preserving successor descent, masked parent climbs,
the unlinked-node return and the CPU/PMU boundary without changing limits?

**Setup.** One actual Linux function from WK's prepared `163930Z` LLVM module.
Its tree successor and comparator are already inlined. Separate native and
eBPF KVM guests compare 2,187 requests using private, original-layout event
trees with 1–255 nodes. Cases vary current positions, duplicate tuples,
PMU address order, wildcard/explicit queries and black/red leaf tags. Three
controls use an unlinked event. Native runs the original and an observation
clone; a model checks exactly the immediate successor in tuple/index order.
The selected body has no cgroup comparison; no cgroup result is inferred.

**Result.** Unsplit rejects with `infinite loop detected at insn 33` after
47 processed instructions. Step and sixteen-call group verify independently
with the 1,000,000-instruction limit unchanged. All **4,374 comparisons**
preserve the next event or NULL, **37,998 ordered reads** and every input byte,
zero errors.

| Calls per entry | BPF slots / JIT bytes | Processed instructions / states | Pending returns |
|---:|---:|---:|---:|
| 1 | 196 / 984 | 355 / 25 | 3,948 |
| 16 | 259 / 1,269 | 417 / 32 | 0 |

Both cuts execute: 2,184 descent and 1,764 parent-climb continuations.
Every pending read prefix matches native and leaves the result sentinel
untouched; at most seven pending returns occur per request. The record is
144 bytes, with no encoding refinement. Completed re-entry is idempotent;
invalid control positions refuse without changes.

**What it teaches.** This iterator tests one successor and ends the group
at a mismatch; scanning onward for another match would change Linux.
Native records 56 CPU-boundary and 1,160 PMU-boundary stops, 504 exhausted
walks, three unlinked returns and 464 matches. Wildcard queries skip the
PMU-context load. An unlinked event returns after its single self-parent read,
before CPU access. Source parent masks and tag bits stay intact; only comparison
logs normalize addresses. Diagnostic nofault reads leave live typed events,
locking, lifetime and compiled re-entry open.

[Analysis](analysis.md), [measurements](measurements.csv), [coverage](coverage.csv),
[comparisons](cases.csv), [native controls](native.csv), [attempts](attempts.csv).
Compressed raw: `results/proto-perf-group-next-verified-steps-20261012-01/`
and `-02/`. The first host controller build rejects an extra CSV format field
before either guest runs. The corrected build and both guests pass on retry;
the expected unsplit refusal remains recorded.

LLVM 18.1.3/BPF v3; existing Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63 image, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`,
GCC 13.3.0/binutils 2.42. Each guest has four vCPUs and 1 GiB RAM.
This is not pristine upstream Linux or WK's current L1 image. No timing claim.

The [native-set stage](../../../../../docs/native-set.md) is followed. Scoped first
imports now have KVM checks; completed full-run WK results remain pending at
selection. No new KOperation, native registration, product change, full batch
or WK gain. Canonical IR, BTF and image are read in place; expanded work is
removed after compressed evidence is retained. LLVM changes and libbpf control
are C++; Python only orchestrates and reports.

```sh
python3 experiments/proto/archive/loops/perf-group-next-verified-steps/run.py \
  --out results/<fresh-run> --source <existing-prepared-module>
python3 experiments/proto/archive/loops/perf-group-next-verified-steps/extract.py \
  --raw results/<fresh-run>
```

The publication extract uses `--raw results/proto-perf-group-next-verified-steps-20261012-02`
and `--prior results/proto-perf-group-next-verified-steps-20261012-01` to retain
the failed build. If WK retires the prepared module, decompress the small
retained `source.bc.gz` and pass `--selected <derived-unit-path>`.

Next distinct candidate: `folio_pte_batch`'s caller-supplied extent and page-table
boundary, subject to re-ranking against WK's completed native-set failures.

## Compiler shape for U

The [exact shared cut, state and resumption description](../integer-parser-verified-steps/README.md#exact-compiler-shape-for-u) applies to this prototype's returning forms. Each taken source backedge stores its own header phase after predecessor values and source effects have been saved, then returns pending. Re-entry dispatches to that header; it does not restart the function or replay earlier source writes. The record size, source loops and measured effects above belong to this experiment; its private memory adapters do not establish live pointer or writer authority.
