# Two core OR retries become stock atomic instructions

Raw evidence is `results/proto-atomic-or-retry-collapse-20261011/`.
The eight recorded stock load controls admit both transformed globals and
both transformed statics; all four originals reject. The separate L1 guest
completes 8,192 native/JIT comparisons and 64 concurrent rounds with zero
differences. Nine adjacent CSVs total 550,312 bytes. This is one scoped
prototype, no whole-image batch, product patch, timing study or WK gain.

## Why these bodies

The saved WK `20261011T002309Z` rows identify `irq_work_claim` (8262, 26 BPF
slots) and `ring_buffer_record_off` (7059, 21) as core atomic writers with
unbounded loops. The IRQ row reports jump complexity but no retained named
body verdict because its original log saturated; the ring-buffer row has a
named infinite-loop rejection. [WK rows](wk.csv) preserves that distinction.
This experiment obtains complete named checks for these two controls only.

The WK scratch unit directory and build driver have been retired. The runner
reads the two selected units from the existing compilation-cache records and
small compressed blobs, and the driver from the earlier bitmap prototype's
saved `driver.gz`. `input-records.json.gz` records those exact small inputs;
the two unit snapshots remain compressed under this run. It neither copies
nor materializes canonical whole-image IR. Both units contain the original
three-block compare-exchange implementation; no native provider substitutes
their bodies or memory operations.

## Transformation and scope

`collapse.cpp` selects by structure, with the function name only choosing the
input body. It requires one volatile i32 load, two strong volatile compare-
exchange sites, identical pointer/mask/alignment, system scope and sequentially
consistent success/failure ordering. The first expected value is the load;
the loop carries the prior compare-exchange aggregate and retries its observed
old word. Both new values OR that expected word with the same constant, and
success branches to the common exit. The exit's old-word PHI, when present,
must select the winning expected word. Calls and other effects beyond debug
records and empty `~{memory}` compiler barriers are refused in this shape.
This is a narrow diagnostic recognizer, not a validated general compiler pass.

One volatile seq_cst atomic OR replaces those two sites and the retry edge.
The initial volatile READ_ONCE and entry compiler barriers remain; retry-only
barriers and failed comparisons disappear with the loop. The old-word exit
value becomes the atomic operation's returned old word; the rest of the
source return calculation is retained. LLVM verifies every changed module.
[Shapes](shape.csv) records three→two blocks, two→zero compare exchanges,
zero→one atomic RMW and one→one volatile loads for each body. The collapsed
IR is identical between the linkage controls except for linkage/debug scopes.

The semantic premise is an OR update of ordinary atomic memory with these
source effects, not arbitrary compare-exchange, MMIO, different updates or a
retry that performs additional work. No numerical iteration bound is assumed.
The finite controls do not prove this recognizer sound on every LLVM module,
nor fully characterize removal of failed comparisons in every memory model.
General applicability and source-level ordering remain compiler obligations.

## Stock admission

LLVM/Clang 18.1.3 generates ordinary BPF v3 objects. The canonical image/BTF
are read in place from `/workspaces/canonical/20261006-2d3e88d9f/`.
The stock guest reports Linux 7.1.8 #10 SMP PREEMPT, October 6 18:08:32 UTC.
Every guest uses `-enable-kvm`, four vCPUs and 4,096 MiB. The loader uses
libbpf's C API and level-two diagnostics in a 256 MiB log buffer; only log
storage changes, not verifier limits or instructions. BTF remains loaded.

| Body | Shape/linkage | Body slots | Processed instructions | Total/peak states | First result |
|---|---|---:|---:|---:|---|
| IRQ claim | Original/global | 26 | 81,930 | 823/823 | 8,193 pending jumps |
| IRQ claim | Original/static | 26 | 61 | 5/5 | Infinite loop |
| IRQ claim | Atomic OR/global | 8 | 12 | 1/1 | Admitted |
| IRQ claim | Atomic OR/static | 8 | 12 | 1/1 | Admitted |
| Record off | Original/global | 21 | 41 | 3/3 | Infinite loop |
| Record off | Original/static | 21 | 30 | 2/2 | Infinite loop |
| Record off | Atomic OR/global | 4 | 8 | 0/0 | Admitted |
| Record off | Atomic OR/static | 4 | 8 | 0/0 | Admitted |

[Admission](admission.csv) reports full load instructions separately from body
slots: 30→12 and 26→9. All compiler stack sizes are zero. The global logs
explicitly validate each root and declare each transformed root safe for
arguments matching its prototype. The arguments are WK's fixed writable
memory regions: `R1=mem(sz=32)` and `R1=mem(sz=256)`, rather than arbitrary
BTF kernel-object origins. The logs' `UNKNOWN` reference-size diagnostic is
followed by that supported memory-extent argument check, not a dropped BTF
contract or program-load error. [BTF linkage](btf.csv) confirms independent
globals versus static caller-context controls. Successful loads' saved errno
22 is stale process errno; their rc is zero.

The stock verifier's own decoded instructions identify IRQ's fetching OR and
record-off's non-fetching OR. LLVM 18 objdump displays these encodings as
`<unknown>` in places; its spelling is not evidence of an unsupported opcode.
The stock checker admits the actual emitted instructions. The source IRQ
result needs the old pending bit; record-off has no returned old value, so
the backend selects a non-fetching form.

## Execution attempts and the completed comparison

[Attempts](attempts.csv) and [guests](guests.csv) retain all five KVM guests:

1. Eight stock proof loads, four accepted/four rejected; no invocation.
2. The initial canonical helper loads objects 3 and 7, then exits 6 looking
   for a `.bss` BTF DATASEC. The fixture's `__wk_arg_0` allocation has no
   global debug metadata and emits no such record; libbpf still creates the
   sole `.bss` map. No BPF entry executes. The helper now uses this known
   sole fixture allocation, of 32/256 bytes, with its word at offset eight.
3. `corrected-exec/` uses that allocation but each helper exits 10 on test-run
   with `repeat=1`. It captures no individual API errno and completes no
   comparison. The first attribution to the repeat option alone is withdrawn.
4. `final-exec/` removes the option and records `errno=524` for both entries,
   still before any BPF entry executes. The canonical image lacks supported
   syscall test-run; inspecting the newer kernel's option checks did not
   establish the configured canonical API. That is the recurring known
   admission-versus-execution distinction.
5. `l1-exec/` reads the existing
   `.build/wk-typed-store-094d11884/image/arch/x86/boot/bzImage` in place.
   It reports Linux 7.1.8 #1 SMP PREEMPT, October 10 19:09:32 UTC. This is the
   test-run-enabled L1 image, not the stock canonical image. The exact same
   accepted BPF object bytes complete every comparison here.

Thus there are eight proof-control loads plus eight additional successful
comparison-helper loads across the four execution attempts. Only the L1
attempt executes BPF entries. The original transport printed an unguarded
completion message despite helper failures; published orchestration now
requires each actual helper rc to be zero. The extractor initially expected
one hyphen in transport log names while the runner emitted two; corrected
path selection reproduces the tables without another guest. Original
sources, actual return codes and logs remain alongside the publication files.

For the native oracle, `wrapper.cpp` adds only an ordinary C ABI entry calling
each unchanged WK unit. LLVM builds its original volatile read/CAS loop for
x86-64; its body is not changed to the proposed OR. This is a separately
built native source-body oracle on ordinary private memory, not an invocation
of Linux's live IRQ queue or trace ring. Each original and BPF call starts
from the same independently initialized bytes.

There are 4,096 sequential inputs per function: eight boundary words followed
by deterministic full-width values. Each test compares the returned value,
the updated atomic word, the complete source-object bytes and all remaining
data-map bytes. All 8,192 cases match, with no neighboring changes.
[Cases](cases.csv) contains every actual return and word. If IRQ claim tested
the new word rather than the fetched old one, its just-set pending bit would
always be one and all 2,048 successful sequential claims would become false;
this negative policy result is derived from the recorded outputs, not a
separately executed wrong BPF object.

Each function also has 32 concurrent rounds. Four native threads, then four
BPF-invoking threads, are pinned to guest CPUs 0–3 and each performs 64 calls
on its separately initialized shared word. Native/BPF phase ordering and
barriers do not establish simultaneous machine instruction overlap, but the
CPU mask is 15 and all calls use their own atomic access. Every IRQ round has
one native and one BPF true result; record-off has no return result. Final
words and all unchanged bytes match, with zero call/affinity errors.
[Concurrency](concurrency.csv) records aggregate outcomes, not paired per-call
linearization order. There are 8,192 concurrent calls per function per build,
16,384 in each build across both functions, plus the 8,192 sequential calls.
This is finite shared-word evidence, not a memory-ordering/publication proof
or a complete Linux concurrency workload.

## Implication and retained data

For these two saved core shapes, exposing the source OR operation eliminates
the verifier-visible retry rather than splitting it into steps. No cap,
source guard, new KOperation or verifier change is needed for these memory
contracts. Functions with conditional acquisition, different updates or
retry effects need other transformations or faithful continuation. The
compiler and U own source recognition, memory authority and integration;
whole-image gain and Linux closure execution are still unmeasured.

Each attempt's source, executable/object inputs, compiler logs, full verifier
logs, guest serial and outputs remain compressed. All work directories are
archived. Raw remains retained; byte-matched scratch copies may retire only
after this analysis and its CSVs are pushed.
