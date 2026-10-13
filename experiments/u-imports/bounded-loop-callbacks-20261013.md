# Source-bounded loops complete through the stock callback helper

| Generic compiler rule | Original functions newly admitted | Representative differential |
|---|---|---|
| Proved maximum backedge count; synchronous stock `bpf_loop` callbacks preserve the ordinary return | **Two scoped original gains:** `i8042_wait_write`, `acpi_os_stall`. Their original native `__const_udelay` calls remain. **Next containing WK acceptance pending.** | **560/560** records match separate native Linux; **108** host comparisons, two NULL comparisons and seven unchanged refusal bodies pass. The Linux hardware bodies were load-only. |

WK's completed `212637Z` native-caller receipts identify both originals as
8,193-jump failures, within U's 184-function jump-limit cluster. The fixed
scope uses their real prepared source units from active WK `025513Z`, the
same frozen compiler stages and registered native declarations, and the same
fixture-free image in both arms. `i8042_wait_write` appears 26 times in the
canonical execution trace. This is source reach, with no BusyBox or closure
gain predicted. The two largest U BusyBox blockers remain `_find_next_bit`
and `pcpu_next_md_free_region`.

The C++ rule is [bounded_loop_callbacks.h](../../tools/componentizer/idioms/bounded_loop_callbacks.h),
registered in the existing loop plugin and wired into refinement before type
preparation. It accepts one natural loop with an unpredicated ScalarEvolution
maximum, or an unsigned chunked countdown. For `x -= min(x, C)`, C positive,
continuing iterations subtract C without underflow; the last subtracts the
remaining x. A w-bit input therefore needs at most `ceil((2^w-1)/C)` visits.
This proves 4,294,968 visits for ACPI's original u32/1000 countdown, including
the largest u32. ScalarEvolution proves 9,999 backedges for the keyboard
poller, requiring at most 10,000 callbacks.

Each callback executes an acyclic returning step. Its source branches, reads,
calls and stores remain; a source return saves its result and stops the
helper. A maximum B backedges requires at most B+1 steps, including completion.
The wrapper keeps the original function signature. It saves arguments once
in its private stack record and returns the saved source result. The stock
helper runs synchronously, with no task handoff or scheduling point. Caller
stack storage remains live; pointer spills preserve the verifier's types and
lifetimes. Original CPU, interrupt, lock and reference obligations remain,
and stock checks may still reject another function's context or memory use.

The current selection covers maximum counts of at least 8,192, at most
8,388,608 callbacks, one loop, no source allocation, at most four integer or
pointer arguments, a void/integer return and at most 256 bytes of private
record. Unsupported functions keep their bodies. There is no compiler-derived
timeout or partial success. Source records for the bitmap and allocator and
their real callers are unchanged by this pass; this rule supplies no bound
for them and leaves their returning-call integration open. No kernel rule,
budget, native-set entry, KOperation or field permission is added.

The final scoped pairs show:

| Original | Loaded instruction slots before / after | Verifier processed before / after | Final verdict |
|---|---:|---:|---|
| `i8042_wait_write` | 28 / 80 | 81,930 / 191 | before: 8,193-jump limit; after: explicitly named global success |
| `acpi_os_stall` | 17 / 71 | 73,725 / 163 | before: 8,193-jump limit; after: explicitly named global success |

The records use 24 and 32 bytes respectively. Final states are 23 total/35
peak for the keyboard body and 19/30 for ACPI, versus 1,643/1,643 and
1,233/1,233 before. The complete failure logs required 64 and 16 MiB buffers;
smaller ENOSPC attempts remain in raw output. Retrying only the log capacity
does not change the object or the 1,000,000-instruction/8,193-jump limits.
The wired refinement recipe produces the same IR as the separately checked
new transformation. Neither hardware body was executed or replaced.

The representative C source uses volatile object fields, a 10,000-iteration
poller with a status read before its timeout test, and the unsigned chunked
countdown. A separate canonical native guest executes the original source;
the registered-L1 guest executes the actual emitted eBPF, with one complete
call per test invocation. All 560 return values, input fields, prefix counts,
read/delay counts, wrapping sums and neighboring guard words match an
independent scalar expectation and the native records. There are 140 live
polls, 140 live countdowns and 280 NULL calls. Poll statuses range from zero
through 10,001, 65,536 and UINT64_MAX; countdowns range through 32,000,000,
requiring up to 32,000 source callbacks. The loaded fixture admits at 447
processed instructions, 49 total/62 peak states. This tests source completion
beyond the jump limit; it does not execute device I/O, calibrated delays or
shared allocator objects.

Host diagnostics compare another 108 source operations, including the full
UINT32_MAX countdown, plus two NULL operations. Seven controls retain their
source bodies: unknown count, oversized count, small loop, nested loops,
address-observed local storage, arbitrary subtraction and signed minimum.
These host results are diagnostics, not kernel execution or a general proof.

Initial scope preparation omitted the native-import pass and could not open
the delay symbol; it supplied no verifier verdict. Restoring the declared
import before the frozen stages repairs the scoped preparation. The direct
fixture then exposed `Invalid arg#1`: debug values alone did not retain the
new callback parameters when finalizing an existing compile unit. Attaching
the retained list after finalization fixes BTF. The next load accepted BTF
but rejected `callback function not static`; the callback also needs the
local-definition debug flag, in addition to internal LLVM linkage. Both
obligations are now emitted by the C++ rule, with source parameter annotations
preserved. The original unnamed-parameter object is independently reproduced
in KVM. Failed attempts remain in raw output; none contributes admission.

Raw evidence: `results/u-bounded-callbacks-20261013/`, with compressed complete
serial logs, commands, verdicts, objects, compiler inputs and failed attempts.
The adjacent [CSV](bounded-loop-callbacks-20261013.csv) extracts verdicts,
counts, identities and every final paired record. The selected image is
`11d33b167c3eff45a75a9aaeae7329227c53f093c60fb1d7ebb2984477d41ab2`;
the separate native image is
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Both guests have four CPUs and 1,024 MiB. LLVM/Clang is 18.1.3; the compiler
header baseline is `c6925b715`, with only this rule/registration overlaid.
Canonical inputs and images are read in place, never copied. Replay actions
are in [the orchestration script](bounded-loop-callbacks-20261013.py).

Annotations added **0**, total **1**. Source nullability and all-writer phase
tables stay unchanged. WK's active run remains frozen; original acceptance
in its next containing run, bitmap/allocator call integration, hub field
nullability and all-eBPF BusyBox execution remain open.
