# One layout epoch for four CPU-local allocator records

The compiled complete-entry runtime now migrates four private CPU-local
allocator records in actual stock per-CPU maps. Separate native/eBPF KVM runs
match **152 accepted/completed entries, 304 original Linux allocator calls and
all four-record state matrices**. Each source entry stays on its selected CPU
and leaves the other three records unchanged. Publication refuses every
incomplete copy prefix, and cancellation retains completed source work and
queued input. Live BusyBox replacement remains zero.

## Target, storage and entries

The target remains admitted `pcpu_block_update`, reached by real Linux per-CPU
allocator callers on BusyBox paths. Its pointer-free record has the previously
admitted 32/40-byte variants and BTF-generated migration. This extends the
[complete-entry input step](entry-set-arrivals-analysis.md) from one private
record to four CPU-local instances, independently of pending WK admission and
real allocator caller/context closure. At this step's start WK still reports
55/1,012 admitted BusyBox-path functions, with its next admission run pending.
No live native/eBPF routing bridge is introduced.

The compiled manager and each source object declare standard BTF-described
`BPF_MAP_TYPE_PERCPU_ARRAY` storage, key zero, with one cell per possible guest
CPU. Old cells are 32 bytes and new cells 40 bytes; all four CPU cells are
retained in each allocation. The compiled initializer sets `first_free` and
`nr_bits` to 128 in every old cell. The native oracle uses one corresponding
record per CPU in native arrays, initialized by the same C operation, and runs
the unmodified Linux algorithm. Its new-layout adapter transfers named values
to the original record, calls that original algorithm and writes values back.

All source calls use actual retained pointers. A test entry selects its CPU,
looks up its typed record once, checks NULL, then calls the original allocator
subprogram directly twice. Its pointer stays retained across a held diagnostic
interval; there is no working-record copy, switching lookup or runtime call
inside the original Linux body. Both layout-specific providers are byte-identical
to the previously admitted pair. Hardware/test entries use a common private
worker; each remains its own root in the component's single ELF object. These
new entry bodies differ from the earlier single-record wrappers.

The C++ test boundary pins each source thread to the selected guest CPU. A
stable operation identity retains that selection in its high 32 bits and the
request sequence in its low 32 bits; neither is an encoded pointer. The two
source scalar arguments remain start/end, unchanged. This fixture's operation
meaning supplies the CPU context before acceptance, and saved acceptance/claim
protect that full identity through migration and record reuse. The selection
supplies no pointer authority: the actual helper lookup, source NULL check,
BTF prototype and verifier bounds establish callable memory facts separately.
Every executed entry returns its actual CPU for comparison with that identity.

Four CPUs are the reserved KVM fixture population, not a product limit. The
controller checks the actual possible-CPU count. Complete source actor, object,
entry, alias and producer membership is supplied: two task slots cover the
actual held/executing and pending source segments, across all four CPUs. This
is not CPU sampling, general Linux per-CPU discovery, GS/address-space lowering,
hotplug or full kernel alias/context closure. These are private CPU records in
real per-CPU maps, not replacement of the native workload's live allocator data.

## Compiled migration and actual failures

Product migration, entry-set, effect and arrival primitives are unchanged.
The new compiled C orchestration reserves four objects in the actual transaction.
Each copy command selects the matching old/new CPU cell, checks both lookups,
invokes the existing generated migrator and advances that exact ordinal only
after success. Out-of-order/repeated ordinals refuse before stores. Python
builds and reports; it generates no migration or kernel transformation.

Eight trials alternate the complete source entry set and layout:

1. A real old syscall runs the first original allocator call and holds its
   source pointer on a pinned CPU. Another accepted input waits with a retained
   CPU selection. Incomplete/rejected replacement loading preserves the old
   records and the waiting input; the successful reload retains both entries.
2. Closing admission makes actual old execution refuse publication and
   retirement. The held call runs its second original call before its segment
   clears. A fresh complete drain captures this completed four-record state.
3. Begin reserves the shared writer. Copy CPU zero, reject a repeated zero copy
   without changing either allocation, and refuse publication with only one
   of four records done. Cancel and preserve the active post-drain matrix and
   the waiting input. New acceptance defers while copying owns the writer.
4. On reverse trials, set CPU three's added prefix to one. The checked inverse
   copies CPUs zero through two into inactive old storage, then refuses
   `ERANGE` on CPU three before stores. Abort leaves the complete active new
   matrix unchanged and the final inactive cell untouched. The first three
   inactive copies remain unpublished; they need no restoration. Repair the
   diagnostic prefix before the next complete migration.
5. Copy all four cells, with publication refusal after each of the first three.
   Damage the second registration predecessor so actual partial publication
   fails and reverses its owned journal. Both predecessor tuples, the active
   matrix and accepted inputs remain intact.
6. Copy all four cells again, still refusing each incomplete prefix. Publish
   both roots, one type version and the journal in one epoch. Claim replacement
   input, refresh old inspection, remove the old journal and close both old
   descriptors while new pending/waiting operations stay retained.
7. Execute both queued inputs and 16 BusyBox scalar requests through the new
   set. Each runs on the CPU retained at acceptance. Compare the returned
   record and all other CPU cells before/after every enclosing entry.

The generated C transfers eight corresponding integers per record, initializes
the added eight-byte prefix to zero, and requires its current default value
for reverse migration. The original named-field correspondence and source
relayout were established in earlier workstream evidence; BTF offsets alone do not
prove semantic identity for arbitrary edits. Both typed allocations remain
resident; only one layout's source graph is callable in an epoch. There are no
escaping/interior pointers to rebase in this fixture.

## KVM results and admission

Raw successful pair: `results/rt-entry-set-percpu-20261013-04/`. Both controller
and BusyBox producer exit zero. Native and compiled complete streams match:

| Observation per guest | Count |
|---|---:|
| Selected CPU records | 4 |
| Accepted / completed enclosing entries | 152 / 152 |
| Original allocator calls | 304 |
| Verified CPU and other-record preservation checks | 152 |
| Successful source entry loads / closes | 26 / 26 |
| Failed second-entry admissions | 8 |
| Publications including bootstrap | 9 |
| Copied cancellations / partial journal reversals | 8 / 8 |
| Refused fourth-record inverses | 4 |
| Incomplete-copy publication / repeated-copy refusals | 56 / 8 |
| Stale or wrong-set migration commands | 32 |
| Full object / transaction / journal / set observations | 58 / 44 / 36 / 34 |
| Full arrival observations | 696 |
| Residual targets / unexpected failures | 0 / 0 |

The 58 object observations contain the entire 128- or 160-byte CPU matrix.
Every one of the 152 source observations retains complete before/after matrices;
all other CPU cells stay byte-identical. Both code variants execute on all four
CPUs. Cancellation retains all active cells; successful copying equates each
old cell's eight integers to its corresponding new cell after the zero prefix.
Reverse failure records three completed inactive copies and the unchanged
fourth cell. The final old-layout records, in CPU order, are:

| CPU | scan/start | contiguous/start | left/right | first | bits |
|---|---|---|---|---:|---:|
| 0 | 15 / 112 | 15 / 112 | 8 / 1 | 0 | 128 |
| 1 | 15 / 112 | 15 / 112 | 8 / 1 | 0 | 128 |
| 2 | 15 / 112 | 15 / 112 | 0 / 1 | 16 | 128 |
| 3 | 15 / 112 | 15 / 112 | 0 / 1 | 16 | 128 |

The compiled manager processes **10,058 instructions**, with the unchanged
1,000,000 work limit. Old/new source roots have 512/514 submitted instructions,
532/534 final kernel slots, five functions and 2,228/2,237 JIT bytes. The
submitted/final difference is 20 slots; both counts and actual raw logs are
retained, without imposing equality or altering verifier budgets. Successful
loads retain original-body named global checks. The private worker is verified
in its caller context, while the original allocator remains a direct global
subprogram. No whole-image batch, new KOperation, native-set entry, compiler
pass, kernel change or verifier change is added.

Both guests use four CPUs and 1 GiB on the same existing L1 Linux 7.1.8 SMP
PREEMPT image, built by Clang/LLD 18.1.3. Image SHA256:
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
The retained project LLVM pipeline is used. Canonical IR, BTF, image, configured
headers and libbpf are read in place. Source, providers, generated C, contracts,
commands, objects, verifier and guest outputs remain compressed under each run.
Actual filtered Linux traces contain 8,469 native / 10,177 compiled allocator
calls, including 5,468 / 6,866 BusyBox calls, without a recorded `LOST`. Those
native kernel workload calls are distinct from the 304 private component calls.

## Timing

These are observed command/entry durations in separately booted guests on a
shared host. All samples remain retained; no difference is attributed to an
optimization across runs.

| Phase | Native median | Compiled median | Samples |
|---|---:|---:|---:|
| Failed source preparation | 31.193530 ms | 18.644033 ms | 8 |
| Complete source preparation | 38.514835 ms | 28.9674775 ms | 8 |
| Final migration begin | 23.830 us | 3.960 us | 8 |
| Four copies plus three incomplete-publication controls | 25.545 us | 25.3805 us | 8 |
| Whole-domain publication | 21.225 us | 3.831 us | 8 |
| Closed interval through publication | 865.505 us | 700.5995 us | 8 |
| Old journal/descriptor retirement | 183.090 us | 84.237 us | 8 |
| Accepted ordinary entry | 245.430 us | 275.271 us | 128 |

The closed interval includes remaining held work, prefix cancellation,
inverse/publication failure controls, observations and all final copies.
The ordinary interval includes pinning, CPU-local record acquisition, before/
after matrix reads, arrival/replay/stale and target checks, transport and CSV
writes. Its compiled maximum is 7.525271 ms. These are not bare-call or
zero-overhead measurements. The original Linux body is unchanged and contains
no switching management operation.

## Retained failures and regression

- `results/rt-entry-set-percpu-20261013-01/`: host source syntax failure; a
  preprocessor terminator shares the struct closing-brace line. Corrected
  conditional formatting changes no Linux body; no guest ran.
- `results/rt-entry-set-percpu-20261013-02/`: emitted source/manager objects,
  then host controller errors because the shared header exposes C BPF helpers
  and map declarations to C++. The controller needs native arrays with C
  linkage. Corrected language/oracle declarations preserve the BPF side;
  no guest ran.
- `results/rt-entry-set-percpu-20261013-03/`: native setup reaches libbpf, which
  refuses `bad call relo against 'rt_entry_a' in section 'syscall'`. The larger
  first test root no longer inlines into the second root. Both test roots now
  call a private common worker instead. Controller exit 7 triggers producer
  cleanup (143); no source entry executes and no compiled guest runs.

The first extractor also expects `unknown opcode ff` for the rejected second
entry. The actual new root begins with a call to its private worker; replacing
that call with `0xff` makes the function table inconsistent. Every per-CPU
negative load reports `number of funcs in func_info doesn't match number of
subprogs`, with zero instructions processed, before opcode decoding. The report
now retains this earlier failure, while the unchanged regression still reports
unknown opcode. No source/object/execution rerun follows that report repair.

The previous `--runtime-handover` mode passes separate native/eBPF KVM under
`results/rt-entry-set-percpu-regression-20261013-01/`: nine runtime loads/closes,
eight replacements, four held calls, four saved continuations and 152 completed
inputs/304 source calls. All 13 complete streams equal the prior pushed
`results/rt-entry-set-runtime-20261013-03/`. Expanded failed work is compressed
only after this analysis and CSV are pushed; raw logs and snapshots remain.

[Results](entry-set-percpu-results.csv), [CPU calls](entry-set-percpu-cpu-calls.csv),
[inputs](entry-set-percpu-arrivals.csv), [operations](entry-set-percpu-operations.csv),
[objects](entry-set-percpu-state.csv), [transactions](entry-set-percpu-migrations.csv),
[journals](entry-set-percpu-effects.csv), [source sets](entry-set-percpu-sets.csv),
[outputs](entry-set-percpu-cases.csv), [admission](entry-set-percpu-verifier.csv),
[programs](entry-set-percpu-programs.csv), [timings](entry-set-percpu-timings.csv),
[medians](entry-set-percpu-measurements.csv), [traces](entry-set-percpu-trace.csv),
[schema](entry-set-percpu-schema.csv), [context](entry-set-percpu-context.csv),
[metadata](entry-set-percpu-metadata.csv), [attempts](entry-set-percpu-attempts.csv),
[runtime regression state](entry-set-percpu-runtime.csv) and
[regression](entry-set-percpu-regression.csv) retain small committed data.
Every CSV is at most 1 MB. Actual kernel per-CPU placement, dynamic object/alias/
producer discovery, source registration idioms, physical reclamation and live
BusyBox caller binding remain open; no live replacement share is gained.

```sh
python3 archive/experiments/rt-component-runtime/run_entry_set.py --percpu --out results/NEW-RUN
python3 archive/experiments/rt-component-runtime/run_entry_set.py --runtime-handover --out results/NEW-REGRESSION
python3 archive/experiments/rt-component-runtime/extract_entry_set_percpu.py \
  --run results/NEW-RUN --syntax-failure results/rt-entry-set-percpu-20261013-01 \
  --linkage-failure results/rt-entry-set-percpu-20261013-02 \
  --entry-failure results/rt-entry-set-percpu-20261013-03 --regression results/NEW-REGRESSION
```
