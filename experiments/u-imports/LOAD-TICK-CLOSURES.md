# Private tick-to-load-accounting closure — 2026-10-07

| Original canonical source body | Compiled | Stock admitted | Running | New credit |
| --- | ---: | ---: | ---: | ---: |
| `calc_global_load_tick` | 1 | 1 | 1 | 1 |
| `do_timer` | 1 | 1 | 1 | 0 |
| `calc_global_load` | 1 | 1 | 1 | 0 |

All three original Linux `2d3e88d9f` / LLVM18.1.3 bodies stay in the loaded
program's BTF. The timer's direct call to the averaging body remains a
compiled call. The tick body is a leaf in this configuration
(`CONFIG_NO_HZ_COMMON=n`); its folded accounting helper is already in its
original LTO body. It occurs in the historical BusyBox trace (20 events).
No undefined object symbols or external source implementations remain.
There is no native function binding, substitution or kernel change.

## Compiler form

The [design](../../docs/idioms/kernel-writes.md#locked-global-counter-update-pilot-design)
preceded the pilot. The C++ LLVM MC lifter recognizes one naturally aligned
32/64-bit LOCK ADD/SUB/OR/INC/DEC with identical memory operands, matching
integer element types, unused flags and the source's full memory clobber.
It emits one sequentially consistent atomic RMW with compiler barriers on
both sides. Unknown alignment, differing addresses/types, missing clobbers,
segments and multiple instructions stay unresolved. Flags needing a result
stay outside this locked rule. No function name or kernel-wrapper case is
present. Only LOCK ADD64 has a real-function guest proof in this round;
the other accepted numeric forms have host controls.

The source tick's LOCK ADD64 updates `calc_load_tasks.counter`; the operation
is never split into an ordinary load/store pair. Empty compiler-barrier
assembly remains in IR and emits no machine instruction. The existing
section pass removes `.smp_locks` metadata before instruction lifting.
The source/BTF write analysis records this atomic eight-byte leaf and two
ordinary eight-byte `rq` leaves (`calc_load_active` at 2856,
`calc_load_update` at 2848), alongside the five preceding global-write
records. These records grant no shared-object permission or ownership.
The original source globals and clock alias share the compiled definitions
retained by the C++ linker; original initialization is preserved.

The compiled fixture owns an unpublished 2,944-byte source-layout run queue,
the four source globals (48 bytes), and surrounding queue guards. It clears
the entire queue before setting its four numeric inputs; unrelated pointer
cells remain NULL. The tick export runs twice, with the timer/average exports
between and after those calls in both orders. Six final words capture the
entire global state. The answer also records intermediate counters and queue
leaves. Every unrelated queue byte is checked against zero, including the
remaining half-word beside `nr_running` and padding; all guards must match.
Whole-word fixture observation uses C's `may_alias` extension with alignment,
width and offset assertions. There is no hash-only state comparison, object
copy-in, staged writeback or native caller helper. This is a directly
initialized private fixture, not a run queue constructed by the scheduler.

## Measured result

Separate **four-vCPU native and BPF KVM guests match 1,024 paired cases,
zero differences**, including every reported word and untouched-byte check.
Every case executes all three source bodies. Each order has 272 initially
due ticks, 130 nonzero first counter updates, 19 negative first deltas and
192 unsigned clock wraps. The timer-first order has 312 second due ticks;
the average-first order has none. The cases include unchanged active counts,
negative counts and source timing arithmetic near unsigned wrap.

Fresh admission of the exact object in the canonical four-vCPU NET=n image
passes: **16,452 analyzed instructions**, unchanged **1,000,000 limit**,
max states per instruction 10 / total 763 / peak 168; **four JIT subprograms,
1,782 JIT bytes**. Execution uses the separately identified `e5604910b`
NET/test-run bed. The saved matching IR, raw BTF, config, map and canonical
image are used; the overwritten canonical ELF is not used. All 26 recorded
input/source/artifact identities were read back unchanged.

Failures remain in the archive. First, LLVM turned the fixture's byte-clear
loop into unsupported `memset`; volatile fixture writes preserved the loop.
That byte-at-a-time fixture then returned `ENOSPC` during stock loading,
with a truncated verifier log (128,695 analyzed instructions reported).
Whole-word clearing and observation preserve its complete zero/unchanged
checks and admit without any source-body, verifier or budget change.
The ordinary-RMW host test also had a stale expectation of a fabricated
per-CPU pointer: all four unsupported forms now remain assembly, which the
corrected assertion checks. No per-message product fix is introduced.

Host diagnostics pass: **ten locked and ten ordinary opcode/width forms,
100,000 differential inputs each**; five arithmetic flag forms with 100,000
inputs each; both original/lifted four-thread sums of 400,000; six locked
refusals; four ordinary refusals; three flag refusals; **11 global-write
controls and 208 M2 working-checkout tests**. Host threads are diagnostics,
not an SMP guest proof. Removed Python product generators remain **0/82**.

U's distinct source contributions move **35→36 compiled/admitted/running
(+1 each)**; private writers/consumers **31→32**. The two consumers were
already credited. M2's latest published result is **55/21,462**
(`16c2a699`), including the preceding global pair; this tick proof awaits
its independent join. General locking/allocation/owned-reference pilots,
complete subsystem admissions and switching admissions remain zero.
Shared global authority, scheduler construction/lifetime, hardware interrupt
contexts, SMP synchronization and all-eBPF boot/BusyBox remain unproven.
No broad rollout is inferred from this private RAM pilot. L1 adds no operation.

Raw: `results/u-load-tick-closures-20261007.tar.gz`, **76 byte-verified
files, 740,654 payload bytes**, SHA-256
`f36a65d6b874a55c4cc49408ce519cf45880f71b84f05d3f5ebcebc6dccb1529`.
Original/lifted tick IR observations, failure logs, actual loaded membership,
all paired outputs, identities, fixture source and types are in that archive.
Cited source/final IR, object, BTF declarations, plugins and test executables
remain under `.build/u-load-tick-closures/`. Redundant intermediate/native
objects (136,394,320 bytes) and expanded raw files were deleted after hash
checks and full archive byte readback.
Object SHA-256:
`03883f9415c8d193213af96781ec980f50ae67cff35412576b830da07e5ff16d`.
Final IR SHA-256:
`c584d7cb3b9098a79b78765e465a14af2eeafefff5b4989b263649867054fdbf`.

## Reproduce

```sh
python3 experiments/u-imports/run-write-closures.py --pilot loadtick \
  --source-linker .build/u-global-write-closures/component-link \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-load-tick-closures \
  --results results/u-load-tick-closures-20261007
python3 tools/componentizer/plan/test_asm_locked_rmw.py \
  --plugin .build/u-load-tick-closures/x86.so
python3 tools/componentizer/plan/test_asm_memory_rmw.py
python3 tools/componentizer/plan/test_asm_memory_flag.py
python3 tools/componentizer/idioms/test_global_write_contract.py \
  --tool .build/u-load-tick-closures/write-contract
python3 -m unittest discover -s experiments/m2-busybox-set -p 'test_*.py'
```
