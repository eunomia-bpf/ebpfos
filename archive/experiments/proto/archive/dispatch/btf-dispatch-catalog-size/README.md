# Typed dispatch with 3, 64 and 512 function entries

## Question

Does the immutable function-address/BTF index keep dispatch inexpensive when
it contains hundreds of real kernel functions, and what does construction
cost? The [three-entry prototype](../btf-indexed-file-dispatch/README.md)
left this size question open. This experiment changes the active catalog
size, keeping the actual calls and executable bytes the same.

## Setup

One module, BPF caller and C++ controller run in four separate four-vCPU,
1-GiB KVM boots: original native Linux calls, then indexed calls with 3, 64
and 512 entries. Each executes the same 32 cases at each of three real ramfs
operation fields: `simple_dir_operations.read` (`generic_read_dir`), `.llseek`
(`dcache_dir_lseek`) and `.fsync` (`noop_fsync`). The source call sites in
`vfs_read`, `vfs_llseek` and `vfs_fsync_range` reuse the preceding narrow
canonical inspection. These are compiled call regions, not complete VFS
callers. The native control calls the original operation fields directly.

Candidate names come from built-in exports in the matching existing build's
`Module.symvers`. The three original targets are required first. Additional
candidates enter only after SC's unchanged frozen guard accepts their exact
core function address and complete, unambiguous same-image BTF prototype.
Absent symbols, data, aliases already present and unsupported descriptions
are skipped. These additional functions supply metadata only: **only the
three original ramfs targets are invoked**. This diagnostic's exported GCC
C-ABI candidates do not replace P's general physical-ABI catalog producer.

All four boots reuse the existing Linux
**7.1.8-00269-gb809cfaaf37b-dirty #63** image, GCC **13.3.0**, binutils **2.42**,
SHA-256 `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
BPF uses LLVM **18.1.3/v3**. This historical diagnostic image differs from
current WK's image and pristine upstream. The prototype changes no image,
product code, verifier rule or budget, and performs no whole-image compiler
run. Canonical IR, BTF and the image are reused in place.

## Result

| Active entries | Read median | Seek median | Fsync median | Initialization | Used index bytes |
| ---: | ---: | ---: | ---: | ---: | ---: |
| Native control | 50 ns | 80 ns | 50 ns | 21.978 ms | 48 |
| 3 | 1,230 ns | 860 ns | 950 ns | 27.455 ms | 48 |
| 64 | 1,030 ns | 750 ns | 820 ns | 730.166 ms | 1,024 |
| 512 | 1,040 ns | 760 ns | 820 ns | 4,546.273 ms | 8,192 |

All **288 compiled/native comparisons and 864 refusal controls pass**, zero
errors. Refusal controls supply another callable target of the wrong
prototype, a one-byte interior pointer, and NULL; all return -EPROTOTYPE
without changing the observed file position or cursor predicate. All three
BPF callers admit at **86 processed instructions / unchanged 1,000,000
limit**, with the original referenced file acquisition/release checks.
Target bodies remain original native code outside that BPF proof.

The 64-entry constructor considers 289 additional candidate names, skipping
228; the 512-entry constructor considers 768, skipping 259. The three
required witnesses are separate. [catalog.csv](catalog.csv) records every
accepted function and prototype. No additional function is credited with
execution or BPF admission.

Each arm reserves the same **8,192-byte index and 4,096-byte callable-address
array**, plus the active-count word; the table reports used index bytes,
not total module memory. Candidate-name data, code and BTF have additional
costs. Even the native arm constructs the three-entry index, keeping the
module and preparation matched, but bypasses it for calls. Initialization
is measured before entry registration, separately from calls and before
printing accepted-entry observations.

Samples are 32 calls per site in sequential boots. Timings include guard
work and the native target, excluding fixture acquisition, field lookup,
transport and construction. Native seek has a 51,970-ns maximum, and the
512-entry read arm has a 245,270-ns maximum; these outliers remain in the
CSV. Lower medians in the larger arms do not establish a speedup from adding
entries. This is not a workload latency or worst-case bound.

## Exact shape for SC

1. Retain the preceding typed entries and original pointer arguments. The
   read entry keeps its nullable buffer, count and position arguments; seek
   keeps offset/whence; fsync keeps start/end/datasync. The internal expected
   prototype witnesses remain the original three functions.
2. During initialization, require all three witnesses. For each extra export,
   resolve its address, reject an existing address, and temporarily insert
   it into the unpublished callable array. Run `checked_function_type` and
   the unchanged `proto_linear_checked_function(address,address)`. Clear the
   slot on refusal. Never register entries until the requested count is
   reached; otherwise fail initialization.
3. Store only `(function_start:u64, prototype:u32, padding:4)` records. Sort
   by unsigned function address and reject duplicates. The index, callable
   array and active-count word are `__ro_after_init`; the emitted module has
   `.data..ro_after_init`. There are no later writes. All arms have identical
   reserved array sizes; only the initialization parameter differs.
4. Search **only the active count** for both target and internal witness.
   Missing exact addresses refuse; never round down an interior pointer.
   Call the unchanged full `ebpfos_checked_type_equal`, then the same typed
   target entry. No same-ID shortcut removes prototype checks.
5. Keep the same fixed-image lifetime: permanent core functions and vmlinux
   BTF, with module/program ownership retaining the entry metadata. Ordinary
   BPF pointer, reference and sleepable-context checking stays in place.
   This supplies no dynamic publication or unloading protocol.

The read fixture passes NULL/count zero to a directory callback; this does
not establish a general buffer contract. Fsync's source i32 return is
sign-extended into the diagnostic observation word. File positions and cursor
presence are compared; complete internal dentry-list effects are not.

## What it teaches

The tested three callbacks remain inexpensive to dispatch with 512 actual
metadata records. Construction still repeats the linear symbol/BTF work and
reaches 4.546 seconds, so publication-time resolution itself deserves attention
before larger deployments. This experiment supplies neither a full-image
latency estimate nor an equivalence proof for all exported prototypes.

The index stores metadata, not code or verifier results. General compiled
callee ABI entries, target-set closure, dynamic updates and type/lifetime
changes remain open. U's [may_goto handoff](../../loops/may-goto-live-loops/README.md)
is unchanged: zero exhaustion on its real workload, explicit timeout on valid
long inputs. It was not rerun here.

[Short analysis](analysis.md), [measurements](measurements.csv),
[construction](setup.csv), [accepted functions](catalog.csv),
[all cases](cases.csv), [shape](shape.csv), [attempt](attempts.csv).
Compressed raw: `results/proto-btf-catalog-size-20261015-01/`.

```sh
python3 experiments/proto/archive/dispatch/btf-dispatch-catalog-size/run.py --out results/<fresh>
python3 experiments/proto/archive/dispatch/btf-dispatch-catalog-size/report.py --raw results/<fresh>
```
