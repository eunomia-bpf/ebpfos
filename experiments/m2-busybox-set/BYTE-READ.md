# Private byte-reader closure join — 2026-10-07

**73/21,462 configured-image functions confirmed closure-complete (0.3401%).**
U `abc86973` adds `memory_read_from_buffer` in a private caller with repeated
compiled `chacha_block_generic` and `chacha_permute`. Both ChaCha members were
already admitted. The joined ledger has **38 successful selections,
67,648 paired cases and zero differences**; arbitrary entry contexts,
complete subsystem admission and all-eBPF boot remain unmeasured.

## Checked evidence

The original-source graph has three definitions and one direct ChaCha edge.
The final graph retains all three with a caller that invokes the source
producer and two reads. No source implementation is undefined. All four
source/caller FUNC bodies remain in the exact object and the fresh
canonical stock admission. Source extraction, oracle ABI projection,
generic memory-intrinsic loop expansion, write declarations, fixture header
and source/final graphs independently reproduce byte-for-byte. The compiler
sources used for the replay match the producer's recorded hashes.

M2 repeats exact-object admission on the saved canonical image in real KVM
with four vCPUs. The unchanged stock verifier processes **8,304 instructions**
at the **1,000,000** limit: max states per instruction **4**, total states
**126**, peak **86**. The producer's separately identified execution bed
reports four JIT subprograms / 2,793 bytes; its native and BPF guests both
report four CPUs and complete successfully.

The [numeric state review](byte_reader_state_review.py) checks all 1,024
paired rows: both returns/cursors, complete intermediate and final 64-byte
outputs, the source export's post-state and every guard. Final state and
guards span **264 bytes**; each printed row has 50 numeric words. It checks
the byte consumer against the bytes produced through the original compiled
ChaCha export, not an independent proof of ChaCha. Every paired output is
identical. Inputs cover available windows 0/32/64, zero/partial/full/clamped
copies and offsets 0/1/31/63/64/65/−1/S64_MAX. The second read targets the
output suffix. This is bounded private-fixture evidence.

## Retained limits and failed context

The C++ write declaration retains the source `void *` byte-store SSA offset
and length, plus the exact cursor store. It grants neither arbitrary pointer
authority nor an allocation, subobject or lifetime proof. Generic intrinsic
expansion retains the source memcpy length and non-overlap precondition;
there is no extra source guard or cap. The native oracle retains the original
intrinsic and branches. Twenty-two write records include the repeated
ChaCha fields and fixture stack/output records.

The earlier variable-window caller still rejects at
`invalid access to map value, value_size=264 off=264 size=1` after **3,920**
analyzed instructions (max/total/peak states **4/52/52**). It ran 1,024 native
cases and zero BPF cases. The successful constant-window object is a
different caller context; it does not repair or establish arbitrary extents
for this rejection. The load-control ledger moves **18→19 contexts**.
The recorded older declaration tool also refuses the same lowered input
before code generation; that diagnostic is not another stock rejection.

This kernel-buffer reader is not a user-memory transfer. The RCU/user-memory
compiler attempts and real fault obligations in
[USER-MEMORY-COMPILATION.md](USER-MEMORY-COMPILATION.md) remain open.
No shared ownership, registration, migration, drain or cross-view operation
is established. Complete subsystem admissions / concurrent KVM switches
remain **0/0**. No general idiom coverage or rollout follows.

## Census and milestone join

[IDIOMS.md](IDIOMS.md) is regenerated with all 73 admitted source functions,
nineteen load controls and four compiler attempts. Disjoint structural
barriers now have 5,854 closed direct graphs unverified / 73 admitted;
497 missing roots, 13,767 reaching unavailable bodies and 1,271 reaching
unresolved indirect calls are unchanged. Conditional idiom tables and
legacy failure association (339/367; 28 mismatches, 438 unclassified)
are unchanged.

[MILESTONE.md](MILESTONE.md) is regenerated: this root occurs in none of the
measured candidate envelopes, so their member sets, scoped counts and pipe
recommendation are unchanged. Pipes still have 145 unavailable names and
423 indirect-call functions in the 3,066-name MC-expanded envelope; their
exact complete closure remains unresolved. A source leaf admission cannot
establish that larger caller or the compiled switching runtime.

## Identities and raw output

Source: canonical Linux `2d3e88d9f`, LLVM18.1.3, matching saved IR/raw BTF,
config and image at `/workspaces/canonical/20261006-2d3e88d9f/`. The
overwritten persistent ELF is not used. Exact object SHA256:
`2492fdf898813cdd4cf0b71248b332e93987d4314b7ec7e342a9535ff1485bab`.
Canonical image SHA256:
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Separate native/BPF execution image: Linux `e5604910b`, SHA256
`171cf5a0b3e34cb7e5f766e4cd75a52ccdf3b009f71593361bad1c177ab100ca`;
upstream verifier source SHA256
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.

Producer archive: `results/u-byte-read-closures-20261007.tar.gz`, SHA256
`829acce2499272ec696ee70d4eb8c4f5e32b37900bfe754a084bf5e3160a133d`.
M2 archive: `results/m2-byte-read-round-20261007.tar.gz`, retaining selected
source/oracle/intrinsic/final projection IR, exact object, producer raw
outputs, independent replay commands and comparison, numeric review,
fresh KVM serial/verifier output and regenerated census. Selected IR is
cited here; large original IR/images remain canonical. Every payload is
read back and hash-compared before removing M2's expanded output. Own replay
build executables are removed; producer files remain untouched. Deleted
product-path Python generators present: **0/82**.
