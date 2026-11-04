# Measurement

The complete RT ELF remains SHA-256
`c88914d1ef381b3154c3c9dc25e90c2b617942f0887058c8e861e24576fbd264`.
Its 842 writer rows remain SHA-256
`664d52253a081177d3ed9cff4f045f4b12bd2a0220b63faf642edb903c712b3c`.
We borrow these and RT's BTF/LLVM inputs in place. We emit no substitute bodies
and do not execute the diagnostic BPF root. Actual global/per-CPU references
retain U's typed storage lowering and real Linux addresses.

`inspect.cpp` reads the original native BTF prototypes and retained LLVM
definitions to generate the ten timing declarations. It also generates C
size/field-offset assertions for every named non-bitfield member of the six
native record types used by the fixture. Native C compilation checks these
against the actual image's BTF. `carrier.c` uses native C completion, waitqueue,
CFS and deadline objects. These private diagnostic objects are never installed
into a real runqueue. They establish body execution with valid test objects,
not the original scheduler caller's complete contract.

For each batch, construct up to32 independent objects, call the original native
function to obtain its complete expected bytes, and reconstruct the starting
objects. Time only the selected direct-call loop and result recording, with
one ordered TSC read at each end. Compare every object's full bytes after the
timer. Pointer-valued list links compare against their own object within the
guest; logical self-link/lock-state words permit a separate-guest comparison.
The constructor/default/global cases repeat the same input four times, not
four distinct states. Completions use done=0,1,32,UINT_MAX. CFS arithmetic uses
zero_vruntime=1000, current=NULL, weights0/1/3/16 and signed weighted runtimes
0/128/−127/1048576. The current-entity branch is untested. The two deadline
constructors read the actual period1000000/runtime950000 globals. No global is
modified for measurement.

The carrier resolves native symbols and compiled GLOBAL indexes before timing,
pins the complete admitted program, and patches all ten static-call targets
outside source calls. A bad final index refuses before any patch. Its only
callers hold one outer fixture mutex across the entire ioctl batch. Source
calls contain no activation lookup, lock, atomic, reference count or switch
counter. Restore all ten targets to native before releasing a parent. This is
the earlier direct timing mechanism, not RT's real-entry switch or journal.

The first derived image was built before replacing per-call reset with
independent objects; it was never booted. Image02 is the final shared image,
SHA-256 `0be87ea6b089dc09969dd8d80f6fcf7a059fe1b77bf6029d71bc8427330c625e`.
`audit.py` checks all19752 original executable-section prefixes/4165610 bytes
before linking, all ten original native function bodies outside existing ELF
relocation bytes, and all2599655 original BTF bytes. The previous exact-BTF
retention helper avoids retyping RT's existing nominal writer contracts.
No original native body, verifier or JIT code is changed.

Raw `attempts/02-native/02-native/` and `attempts/03-compiled/03-compiled/`
contain compressed samples, complete verifier logs, JIT bodies and readbacks.
Four CPUs/2GiB, CPU0 pinning, preemption/IRQs disabled across each fixture batch,
bpf_stats_enabled=0, and actual `tsc` readback
before/after both guests. TSC rates2199950/2199949kHz are used independently;
ticks are not PMU cycles. Each copy/input/path has63 individual-call windows
and31 windows of32 calls, with path order alternating and warmups excluded.
Three identical compiled copies stay resident. The clocks' ~10ns individual
grid prevents a sub-nanosecond single-call claim. Nothing subtracts the timer
floor. [Latency](latency.csv) preserves copy medians, p99 and maximum outliers;
batched means' tails are not individual-call tails.

# Attribution and remaining work

The new functions have zero LLVM spill slots and no loops in the retained
whole-object census. No saved loop state is used. Completion functions each
retain two direct E8 calls to the same original native lock functions as native
code. Their nonzero-count medians are close to native; the result does not
price a general native-call boundary independently of source branches and
register saves. CFS division and deadline initialization also remain close on
the tested states, despite larger compiled machine code.

The largest new median excess is1.25–1.56ns in the two global readers. Native
`housekeeping_enabled` is24 bytes versus82 JIT bytes; `sched_clock_stable`
is17 versus75. Each JIT body materializes the real global address, checks its
range, then reads the source scalar field. These are the normal JIT's guarded
kernel-record reads. The source LLVM contains a volatile scalar load; neither
body has a compiler-inserted NULL branch, native call or spill slot. This
explains an extra code path; only a measured representation change can price
the guard separately from prologue, address materialization and predicate
code. Do not remove the normal guard or declare a mutable key constant.

The full135 census remains two spilling originals/72B,48 inserted NULL sites,
nine native-call sites/five source bodies and four loop bodies. Ten newly
timed functions plus63 previously timed globals cover73 distinct originals;
62 remain untimed. All ten new names are admitted in WK142559Z's206-member
table, but this experiment measures RT's older linked object, not newer emitted
bytes. Current table membership is recorded independently in coverage.csv.

Across existing studies, the largest demonstrated compiler penalty remains
[wide division](../sched-cputime-body-cost/README.md): guarded ordinary divide
and scalar outlining remove roughly150ns on zero-high inputs. The
[PELT table](../../../../../../experiments/proto/archive/performance/sched-body-cost/README.md) and
[checked task inputs](../sched-task-body-cost/README.md) remove smaller
measured costs. Those different objects/images/protocols cannot be summed into
a whole-set runtime ranking. Spills and saved loop state still lack an
independent causal price over the remaining set. This result supplies no new
compiler optimization, WK admission gain or real-entry execution count.

RT's subsequent shared-object run is read back independently by
`rt_readback.py`, without running another guest. Raw
`results/rt-scheduler-switch-20261015-05/entry-kvm-01-{native,compiled}/`
records111 native candidates and87 installed compiled entries,87 compiled
observers, zero controller errors, successful whole-set version changes,
cancel/rollback and a stale-version refusal. [Counts](rt-readback-counts.csv),
[journal](rt-readback-journal.csv), [every timing row](rt-readback-timing.csv).
Six compiled functions have retained source samples;87 installed entries do
not establish87 distinct executions. The native arm samples nine functions.

Those RT fentry/fexit intervals use TSC-backed `bpf_ktime_get_ns` and retain
observer work. They carry no matching per-call inputs, and the native candidate
set differs. A native PELT CPU slot ends with depth2; idle and average-runtime
samples contain roughly26.6-second maxima. These observations remain in the
extract. They cannot price direct binding or replace the same-input body
measurements above; no causal native/compiled ratio is calculated.

The current RT draft, retained separately in
`results/proto-sched-linked-state-cost-20261015-01/rt-readback/`, explicitly
permits old frames while keeping old code pinned. Its stop-machine callback
follows the text update and establishes publication visibility. This does not
establish the design's stronger whole-call epoch drain. RT owns completing and
reporting that property; this readback certifies neither the uncommitted draft
nor physical retirement. It adds no prototype-owned real-entry count and does
not alter RT's switch implementation.


Retained artifacts: `results/proto-sched-linked-state-cost-20261015-01/work-retained.tar.gz` preserves 120 regular files and 20 symbolic links. Every regular-file hash and symbolic-link target was read back before removing only the owned prototype scratch after its analysis and data extracts were pushed. [Retention sizes/hash](retention.csv). Compressed guest output, verifier logs, extracts and receipts remain. Borrowed RT/canonical inputs were not removed. Restore the prior state fixture and this work tree from their archives before reproduction.
