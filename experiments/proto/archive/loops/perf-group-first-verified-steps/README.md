# Returning steps for the first perf event group

**Question.** Can the unchanged generic loop cut admit
`perf_event_groups_first`, retaining signed CPU comparisons, optional PMU
matching and the saved leftmost event without changing verifier limits?

**Setup.** One real Linux function from WK's prepared `163930Z` LLVM module.
Its comparator and tree search are already inlined. Separate native and eBPF
KVM guests compare 1,766 requests on private, original-layout event trees
with 0–255 entries. Cases vary duplicate keys, PMU address order, signed CPU
boundaries, wildcard PMU queries and an absent PMU identity. Native runs the
original and an observation clone; an independent linear equality search
over tuple/index order checks the first matching event.

The actual optimized signature takes a root node, a 32-bit CPU and an optional
PMU pointer. It promotes the source tree-root load and removes the cgroup
argument. These runs measure that selected CPU/PMU form; they establish no
cgroup comparison result.

**Result.** Unsplit rejects with `infinite loop detected at insn 52` after
264 processed instructions. Step and sixteen-call group verify independently
with the 1,000,000-instruction limit unchanged. All **3,532 comparisons**
preserve the first event or NULL, **40,184 ordered reads** and every input
byte, zero errors.

| Calls per entry | BPF slots / JIT bytes | Processed instructions / states | Pending returns |
|---:|---:|---:|---:|
| 1 | 198 / 1,058 | 301 / 24 | 5,880 |
| 16 | 261 / 1,343 | 403 / 32 | 0 |

There are 494 native matches and 1,272 misses. In 110 matches, the saved
answer differs from the final visited node. All 253 wildcard queries skip
the PMU-context load, including 100 matches. Every pending read prefix matches
native and leaves the result sentinel untouched; at most seven pending returns
occur per request. The record is 216 bytes, with no encoding refinement.

**What it teaches.** A first match is a candidate, not the end of this search:
the source keeps descending left to find the first event in the matching
group. The cut must preserve both cursor and candidate. NULL PMU is a wildcard,
not an invalid query, and it must retain the source's skipped loads. Four-byte
CPU reads keep signed comparison behavior while PMU identities keep address
ordering. Diagnostic nofault reads isolate these compiler rules; live typed
events, locking, lifetime and compiled re-entry remain open.

[Analysis](analysis.md), [measurements](measurements.csv), [coverage](coverage.csv),
[comparisons](cases.csv), [native controls](native.csv), [attempt](attempts.csv).
Raw: `results/proto-perf-group-first-verified-steps-20261012-01/`.
The first build and both guests pass; the expected unsplit refusal is retained.

LLVM 18.1.3/BPF v3; existing Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63 image, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`,
GCC 13.3.0/binutils 2.42. Each guest has four vCPUs and 1 GiB RAM.
This is not pristine upstream Linux or WK's current L1 image. No timing claim.

The [native-set stage](../../../../../docs/native-set.md) is followed; completed
matching-image WK results remain pending at selection. No new KOperations,
native registration, product change, whole-image batch or WK gain. Canonical
IR, BTF and image are read in place; raw output is compressed. LLVM changes
and libbpf control are C++; Python only orchestrates and extracts reports.

```sh
python3 experiments/proto/archive/loops/perf-group-first-verified-steps/run.py \
  --out results/<fresh-run> --source <existing-prepared-module>
python3 experiments/proto/archive/loops/perf-group-first-verified-steps/extract.py \
  --raw results/<fresh-run>
```

If WK retires the prepared module, decompress the retained small
`source.bc.gz` and pass `--selected <derived-unit-path>`. Expanded work is
removed after compressed source, object and guest evidence is retained.

Next distinct candidate: `perf_event_groups_next`'s successor traversal and
CPU/PMU match boundary, subject to re-ranking against WK's completed
native-set failures.

## Compiler shape for U

The [exact shared cut, state and resumption description](../integer-parser-verified-steps/README.md#exact-compiler-shape-for-u) applies to this prototype's returning forms. Each taken source backedge stores its own header phase after predecessor values and source effects have been saved, then returns pending. Re-entry dispatches to that header; it does not restart the function or replay earlier source writes. The record size, source loops and measured effects above belong to this experiment; its private memory adapters do not establish live pointer or writer authority.
