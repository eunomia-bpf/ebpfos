# File assembly compilation

**Latest batch: `sha256_ni_transform` passes stock admission and separate
native/eBPF KVM differential tests.** The 761-byte body comes from the
image-matching `lib/crypto/x86/sha256-ni-asm.S` object, with its observed C ABI
`void (ptr, ptr, i64)`. LLVM MC rebuilds the control flow and emits ordinary
scalar LLVM IR from the decoded instructions. Its local read-only table is
retained with the ELF section alignment. No replacement body is linked.

Compiler commit `9c0baeab` adds opcode rules for `SHA256MSG1rr`,
`SHA256MSG2rr`, `SHA256RNDS2rr`, `PALIGNRrri`, `PUNPCKHQDQrr` and `PADDDrm`.
Operands are read before overlapping register writes; arithmetic wraps at
32 bits, integer flags and legacy upper vector lanes are preserved. Aligned
loads are checked after register SSA construction, before attaching proved
alignment metadata. Pointer-state recovery also handles constant-expression
addresses of globals. The rules and their instruction definitions are in
[assembly-sha256.md](../../docs/idioms/assembly-sha256.md).

Compiler commit `dbb44386` expresses exact invariant loop counts proved by
LLVM ScalarEvolution as scalar induction. The assembly's pointer-end loop
has exact backedge count `((64*nblocks - 64) /u 64)`, including the original
modular arithmetic. The lowering preserves this expression and every body
execution; it introduces no assumed block count or execution cap. Its proof
requirements and exclusions are in
[exact-loop-counts.md](../../docs/idioms/exact-loop-counts.md).
LLVM's source-order instruction scheduler keeps spills within the unchanged
BPF stack limit. Pilot commit: `6e9da1d6`.

Raw success: `results/p-asm-sha-ni-exact-20261007/`. **All 1,024 separate
original native/eBPF pairs match**, with one or two 64-byte input blocks,
state offsets 8–15, the complete 128-byte state/guard buffer and unchanged
128-byte source. Independent SHA-256 compression review agrees on all cases;
the review itself matches twelve complete `hashlib` hashes with standard
padding. Separate LLVM-native KVM diagnostics also match all 1,024 cases.
The original assembly oracle uses the unchanged object. Zero-block calls,
larger buffers and original kernel caller/FPU contexts remain unmeasured.

Canonical stock admission uses the original Linux 7.1.8 `#10` four-CPU KVM
guest and LLVM 18.1.3 BPF v3: **12,770 instructions processed at the unchanged
1,000,000 limit**, max/total/peak states 4/9/9, 19,487 JIT bytes and two
retained subprograms, including `sha256_ni_transform`. Separate eBPF execution
uses Linux `7.1.8-00269-gb809cfaaf37b-dirty #63`, four CPUs, with 19,495 JIT
bytes. These are private fixture contexts, not admissions of the original
kernel callers.

Retained negative controls are `p-asm-sha-ni-initial-20261007` (missing
opcode), `p-asm-sha-ni-pointer-20261007` (default scheduler exceeds the
512-byte stack limit), and `p-asm-sha-ni-source-20261007` (stock verifier
follows the pointer-end test into a third block and rejects offset 256/256).
They have no qualified differential summary. Host diagnostics pass for 267
assembled opcode fixtures and 1,376 native/lifted input pairs, all 256
PALIGNR immediates, register aliases, flag consumers and alignment failures;
the twelve existing lifter diagnostics pass. Pointer/global walks and 1,024
exact-count buffer comparisons also pass as bounded compiler diagnostics.

The C++ source graph was re-emitted with eleven added assembly definitions.
Both measurements use the committed M2 ledger and analysis at
`8898ef42adafa6c53b2328ff3255e7adbeff6054`; concurrent lane changes are excluded
from this **lane-local original-graph comparison**:

| First structural barrier | Previous ten definitions/admissions | With SHA-NI |
| --- | ---: | ---: |
| No root IR body | 487 | 486 |
| Closure reaches unavailable body | 13,762 | 13,761 |
| Closure reaches unresolved indirect call | 1,271 | 1,271 |
| Closed direct graph, unverified | 5,850 | 5,851 |
| Confirmed closure-complete | 92 | **93** |

The headline is **93/21,462 (0.4333%)**. One additional existing caller,
`sha256_blocks_ni`, leaves the unavailable-body barrier and reaches **closed
direct graph, unverified**. Its next recorded requirements are source writes
and unknown native effects; its actual context still needs compilation and
admission. Only the tested assembly root receives new closure-complete
credit. The six cumulative caller transitions include the previous three
Blake2s wrappers, `fixup_bad_iret` and `folio_copy`. Raw commands, graph,
same-ledger comparisons, incremental report, original object, compiler/runner
binaries and guest logs are retained with the success run. The shared M2
report is not overwritten. `__SCT__*` remains lane SC's runtime bindings;
fault recovery, hardware entry and task-switch obligations remain below.

**Latest batch: `memcpy_orig` now passes stock admission and separate
native/eBPF KVM differential tests alongside `memset_orig`.** The complete
MC-decoded bodies remain ordinary compiled subprograms. Generic C++ LLVM
rules preserve the original arithmetic and pointer relations:

- Byte-width address projections use the same private-call argument rule as
  alignment masks; copy's two pointers consume two additional scalar arguments.
- [Guarded integer round trips](../../docs/idioms/guarded-integer-roundtrips.md)
  share the restored narrow count with its original full-width count, using
  existing source guards and constant cancellation modulo the narrow width.
- [Pointer identities](../../docs/idioms/pointer-identities.md) eliminate an
  address calculation only when ScalarEvolution proves it equals a dominating
  pointer with the same origin.
- [Coupled cursor induction](../../docs/idioms/pointer-induction.md) computes a
  loop cursor from its original buffer pointer and an existing count with the
  same recurrence step. It preserves every access and the original loop test.
  Late LLVM loop strength reduction is disabled for recovered pointer state
  so code generation retains these scalar-derived addresses.

Compiler commits are `2fb707fd` and `9bb5a9c9`; the pilot is `48e6f072`.
Host diagnostics pass for these rules, including 1,024 forward/backward buffer
cases with guard bytes and narrowing boundaries around `2^32`. They are
bounded compiler diagnostics, not execution or whole-kernel proofs.

Raw success is `results/p-asm-memory-narrow-count-20261007/`: **1,024 separate
original native/eBPF pairs, zero differences**, comprising 512 copy requests
and 512 fill requests. Lengths are 0–96 and source/destination offsets are
8–15. Each comparison includes the complete 128-byte destination, unchanged
128-byte source and return value. Independent numerical review also matches
all 1,024 cases; LLVM-native lifted code matches separately as an instruction
semantics diagnostic. Original `.S` object bytes are unchanged; the oracle
only exposes the local ELF symbols for linking.

Both fixtures actually allocate 256-byte-aligned buffers. LLVM global
alignment alone was insufficient: libbpf's static data map in the retained
negative controls has an address ending in `0x58`. The fixture now retains
its buffers' global BTF linkage, which selects a mmapable array with
page-aligned storage. A C++ libbpf observer records the actual map flags and
rejects a missing allocation guarantee when more than eight-byte alignment
is requested. Both successful guests record `flags=1024` (`BPF_F_MMAPABLE`)
and `requested_alignment=256`. This corrects an observed fixture allocation
bug; it adds no source predicate, assumed address bits or native binding.

Canonical stock admission is the original Linux 7.1.8 `#10` four-CPU KVM
guest, LLVM 18.1.3 BPF v3: **6,350 instructions processed at the unchanged
1,000,000 limit**, max/total/peak states 4/143/76, 3,367 JIT bytes and three
retained subprograms, including both original bodies. Separate eBPF execution
uses Linux `7.1.8-00269-gb809cfaaf37b-dirty #63`, four CPUs, with 3,379 JIT
bytes. Original kernel callers, larger lengths, overlapping buffers and
callers without the required address projection facts remain unmeasured.
The local entry declarations are explicit C ABI test boundaries; they do not
invent constraints for unobserved original callers.

The compiler failures remain raw negative controls:
`p-asm-memory-projections-20261007` rejects the restored narrow/full-width
count difference; `p-asm-memory-roundtrips-20261007` rejects independent
pointer/count cancellation; `p-asm-memory-identities-20261007` and
`p-asm-memory-induction-20261007` reject the backward-loop store;
`p-asm-memory-count-addresses-20261007` gets past that loop but rejects the
separately reconstructed narrow tail count. None qualifies an eBPF execution
or the incorrectly aligned allocation.

The C++ source graph was re-emitted from the same canonical module with ten
lifted definitions. A frozen committed M2 ledger and analysis at
`48e6f0721328f6008ed6bdfedc92890cae1e968b` give this **lane-local original-graph
measurement**, with both joins using that same snapshot:

| First structural barrier | Previous admissions | With copy admission |
| --- | ---: | ---: |
| No root IR body | 487 | 487 |
| Closure reaches unavailable body | 13,762 | 13,762 |
| Closure reaches unresolved indirect call | 1,271 | 1,271 |
| Closed direct graph, unverified | 5,855 | 5,854 |
| Confirmed closure-complete | 87 | **88** |

The headline is **88/21,462 (0.4100%)**. This batch qualifies one additional
private copy root; **zero additional existing callers leave the unavailable
body barrier**. The five cumulative original caller transitions remain closed
direct graph, unverified: the three Blake2s wrappers, `fixup_bad_iret` and
`folio_copy`. `__memcpy` is not credited from its callee's private fixture.
The shared M2 report is not overwritten; the raw run retains both joins,
source graph, ledger/analysis snapshot, commands, compiler binary identity,
source objects, guest output and stock logs. `__SCT__*` stays in lane SC.
Entry, context switch and fault recovery remain the P7/P8 obligations below.

**Latest batch: the original `memset_orig` body passes stock admission and
separate native/eBPF KVM differential tests.** Three generic C++ compiler rules
preserve pointer structure through its decoded register arithmetic:

- [Pointer register state](../../docs/idioms/pointer-register-state.md) recovers
  typed pointer PHIs, selects and non-inbounds byte GEPs from full-width integral
  register graphs. Every incoming state must have a pointer seed; mixed scalar
  arms and pointer-derived offsets remain excluded. Commit: `317df778`.
- [Private-call address projections](../../docs/idioms/pointer-argument-bits.md)
  pass the exact low address bits as a scalar argument when every compiled
  caller already supplies a proved expression. The actual aligned allocation
  and its byte offset prove the original `RDI & 7` predicate. No alignment or
  memory authority is asserted. Commit: `bf7a54d6`.
- [Scaled nonzero guards](../../docs/idioms/scaled-nonzero-guards.md) share the
  original guarded quotient with its zero test when LLVM proves the discarded
  bits zero. This prevents the verifier from following an impossible zero-count
  countdown through wraparound. It changes neither the predicate nor the loop
  count. Compiler/pilot commit: `0e7eaec0`.

The existing `ebpfos-memory-loops` pass expands the variable LLVM memset that
ordinary optimization recognizes after pointer recovery. The complete decoded
assembly body remains compiled code; no per-function implementation, native
binding, added runtime guard, bytecode rewrite or verifier change is involved.
Host diagnostics pass for pointer recurrence loads, modular address choices,
excluded forms, 1,024 private-call projection write sequences and 1,024 guarded
countdown effects with guard bytes. These are bounded compiler diagnostics.

Raw success is `results/p-asm-set-scaled-20261007/`. **1,024 separate original
native/eBPF request pairs have zero differences**, comparing the complete
128-byte destination, unchanged 128-byte source and return value. The fixture
uses lengths 0–96 and all eight destination offsets 8–15; its two request tags
repeat the 512-seed series. Native code generated from lifted IR also agrees,
as a separate instruction diagnostic. The native oracle exposes the local
symbol of the image-matching `arch/x86/lib/memset_64.o`; its bytes are unchanged.

Canonical stock admission is the original Linux 7.1.8 `#10` four-CPU KVM guest:
**4,184 instructions processed at the unchanged 1,000,000 limit**, max/total/peak
states 4/118/51, 1,081 JIT bytes and two retained subprograms, including
`memset_orig`. Execution uses the separately identified Linux
`7.1.8-00269-gb809cfaaf37b-dirty #63` four-CPU guest, with 1,089 JIT bytes.
The original kernel caller contexts and larger lengths remain unmeasured.

The negative controls are retained. Pointer recovery initially exposes a
variable `llvm.memset` unsupported by BPF code generation in
`results/p-asm-set-pointer-clean-20261007/`; its native diagnostic passes but
it has no BPF admission. After ordinary memory-loop expansion, the execution
guest's stock verifier rejects an impossible wrapped qword-tail countdown
at map offset 262/256 in `results/p-asm-set-pointer-visible-20261007/`.
Its 2,982 processed instructions and raw rejection are retained. The quotient
guard rule addresses that observed failure. Neither control is qualified.

For source-graph measurement, the same MC body is lifted using a native-target
C ABI fixture and linked into the prior canonical module. The fixture's
`void *(void *, int, unsigned long)` declaration is an explicit private test
boundary, not an ABI discovered in the original M2 callers: that graph has no
direct call to this local assembly entry. This adds an ordinary source body
without changing existing caller edges, inline assembly or indirect sites.
Joining the committed M2 ledger at
`0e7eaec0465c5549a53aaa187d10bd65d993304d` gives the **lane-local original-graph
measurement** below; the raw directory records the full resolved revision.

| First structural barrier | Original graph | Previous nine definitions | With ten definitions |
| --- | ---: | ---: | ---: |
| No root IR body | 497 | 488 | 487 |
| Closure reaches unavailable body | 13,767 | 13,762 | 13,762 |
| Closure reaches unresolved indirect call | 1,271 | 1,271 | 1,271 |
| Closed direct graph, unverified | 5,846 | 5,855 | 5,855 |
| Confirmed closure-complete | 81 | 86 | **87** |

The saved headline is **87/21,462 (0.4054%)**. This batch adds one qualified
private fill root and **zero additional existing callers leave the unavailable
body barrier**. The same five cumulative caller transitions remain closed
direct graph, unverified: the three Blake2s wrappers, `fixup_bad_iret` and
`folio_copy`. The shared M2 report is not overwritten. Source graph, both
same-ledger measurements, commands, ledger/analysis snapshot, LLVM diagnostics,
raw guest output and verifier logs are retained with the success run.

**Latest batch: module-assembly attribution and immediate stores.** The C++
census now parses original module assembly through LLVM MC, including labels,
weak attributes and single-symbol assignments. Of the original 54 decoded
but unattributed extents, **47 are weak aliases of the existing C IR body
`sys_ni_syscall`**. Each alias and target has exactly the same address and size
in the saved image; the target's debug source is `kernel/sys_ni.c`. These are
additional names for existing code, not 47 independent assembly bodies. They
are attributed in the census and remain unqualified in the measurement;
configured alias linking and entry ABI obligations remain.

LLVM MC also finds four non-trampoline module-assembly labels. Reassembling
the unchanged assembly from the `alternative.c` bitcode compilation unit
produces **exact image-matching bytes** for `int3_selftest_asm`,
`int3_selftest_callee` and `nop_func`. The census now has 69 matching object
definitions, up from 66. The remaining four unattributed extents are the
module label `__static_call_return` and the three `__pi_*startup_64*` boot
functions. All original 120 lane rows and all 497 missing-body rows remain
accounted for; `__SCT__*` stays with lane SC. The source-matching update is
`22b2b2cc`; raw inputs, reconstructed object, MC reports and the complete
census are in `results/p-asm-attribution-20261007/`. No source filename or
register ABI is inferred from a symbol spelling.

The normal whole-function lifter accepts the reconstructed ELF object.
The new **per-opcode immediate-store rule** handles byte, word and dword
constants and the sign-extended dword immediate in a qword store. Address
calculation uses the decoded MC memory operands; stores preserve flags and
registers. This implements `MOV8mi`, `MOV16mi`, `MOV32mi` and `MOV64mi32`,
with no function cases or source-text matching. Twelve lifter diagnostics
pass, including 256 native instruction comparisons with unaligned stores,
guard bytes, sign extension, and carry/zero flags. Module-assembler tests
also check emitted bytes, ELF relocations, alias reassignments, offset
expressions and incomplete-parse reporting. Compiler/pilot commit: `4ce8299f`.

**`int3_selftest_callee` is admitted and executed as an eBPF subprogram.**
In `results/p-asm-module-store-20261007/`, **1,024 separate native/eBPF KVM
pairs match all 32 bytes** of the private buffer, including all eight possible
store positions and unchanged guard fields. The native oracle uses the
image-matching original instruction bytes. Its local symbol is exposed for
linking; unrelated export/initcall records are discarded, with code bytes
unchanged. Native code generated from lifted IR also matches, as a separate
diagnostic. Canonical stock admission is Linux 7.1.8 `#10`, four CPUs:
**78 instructions processed at the unchanged 1,000,000 limit**, states
0/2/2, 305 JIT bytes and two retained subprograms. The separately identified
execution guest remains Linux `7.1.8-00269-gb809cfaaf37b-dirty #63`, four CPUs.

`nop_func` also has a lifted IR definition, but LLVM removes its empty call
from the private fixture. The retained missing-body-record control is in
`results/p-asm-module-helper-immediate-20261007/`; it is not qualified.
`int3_selftest_asm` still needs a one-opcode INT3 meaning, P7 exception context
and its compiled exception notifier's register/stack edits. Executing its
plain callee does not establish that exception path. The initial missing
`MOV32mi` failure remains in `results/p-asm-module-helper-20261007/`.

The re-emitted C++ source graph contains nine added assembly definitions,
including both newly lifted module bodies. Joining the committed M2 ledger
at `4ce8299fba8f5acbc4e611bb2f594029cf0d9cc0` gives this **lane-local
original-graph measurement**:

| First structural barrier | Original graph | With nine assembly definitions |
| --- | ---: | ---: |
| No root IR body | 497 | 488 |
| Closure reaches unavailable body | 13,767 | 13,762 |
| Closure reaches unresolved indirect call | 1,271 | 1,271 |
| Closed direct graph, unverified | 5,846 | 5,855 |
| Confirmed closure-complete | 81 | **86** |

The saved headline is **86/21,462 (0.4007%)**. In this ledger snapshot the
previous seven assembly definitions qualify 85 roots; this batch adds the
one store-helper root. **Zero additional existing callers leave the
unavailable-body barrier.** The same five cumulative caller transitions
remain closed direct graph, unverified: the three Blake2s C wrappers,
`fixup_bad_iret` and `folio_copy`. Neither the 47 attributed weak aliases nor
the no-op body is counted as an admission. The raw graph, committed ledger,
analysis, command and measurement are in the completed store run. The shared
M2 graph/report is not overwritten.

**Latest optimization batch: both Blake2s assembly bodies now generate BPF
within the stock 512-byte stack limit.** A generic C++
[constant-pointer-offset transformation](../../docs/idioms/constant-pointer-offsets.md)
recovers non-inbounds byte GEPs from integral pointer round trips. LLVM complete
unrolling of the exact ten-round loop then exposes the original read-only
permutation bytes to ordinary constant-load folding. Dynamic permutation
selections disappear before register allocation. The transformation preserves
pointer values and source effects and ordering. Verifier rules and limits are
unchanged; no scratch map or native replacement is added. The compiler change
is `d19f47bb`.

The actual AVX body now passes stock admission in the original canonical
Linux 7.1.8 `#10` four-CPU KVM guest: **14,363 instructions processed at the
unchanged 1,000,000 limit**, max/total/peak states 4/25/25, 11,760 JIT bytes,
two subprograms. Loaded BTF records retain `blake2s_compress_avx512` and the
test driver. In the separately identified execution guest, all **1,024 eBPF
cases agree with the independent arithmetic review**, including the complete
128-byte state and unchanged 256-byte source. Raw:
`results/p-asm-blake-avx-folded-20261007/`.

**The AVX root remains unqualified for closure-complete measurement.** The
separate original native AVX512 assembly body still exits with `Illegal
instruction`, status 132, because this KVM CPU lacks AVX512. Its successful
LLVM-native IR diagnostic and the eBPF arithmetic review do not establish
same-function native equivalence. The runner retains `bpf-control.json`,
returns failure and emits no qualified `summary.json`. The caller's feature
predicate and P7 FPU/context contract also remain open. No CPU feature was
forced and no instruction interpreter or alternate native oracle was used.

The SSE body provides the shared-pipeline regression:
`results/p-asm-blake-sse-folded-20261007/` has **1,024 separate native/eBPF
KVM pairs and zero differences**, with the same full state/source comparison
and independent arithmetic review. Canonical stock admission processes
14,220 instructions, states 3/25/25, 12,030 JIT bytes, two retained
subprograms. Complete unrolling increases this SSE fixture's JIT size from
2,716 to 12,030 bytes; no performance improvement is established. This is a
repeated control, not additional coverage. Execution
for both pilots uses Linux `7.1.8-00269-gb809cfaaf37b-dirty #63`, four CPUs;
the guest identities and raw outputs are retained separately. Host diagnostics
check nested constant expressions, PHI dominance, modular positive/negative
offsets, aligned OR, and unchanged narrow/non-integral/short-index pointers;
the existing constant-loop-count diagnostics also pass.

Re-emitting the C++ source graph and joining the committed M2 ledger at
`8155ef596b224c91c7dfaa690cc20ebca24ff621` gives the following **lane-local**
original-graph measurement. The AVX control is excluded; only successful
same-function differential summaries supply assembly admissions.

| First structural barrier | Original graph | With seven assembly definitions |
| --- | ---: | ---: |
| No root IR body | 497 | 490 |
| Closure reaches unavailable body | 13,767 | 13,762 |
| Closure reaches unresolved indirect call | 1,271 | 1,271 |
| Closed direct graph, unverified | 5,847 | 5,855 |
| Confirmed closure-complete | 80 | **84** |

The headline is **84/21,462 (0.3914%)**, unchanged by this optimization batch.
The concurrent key-erasure admission accounts for the ledger's increase from
the previous snapshot. **Zero additional existing functions leave the
unavailable-body barrier in this batch.** Across this lane's seven definitions,
the same five callers have moved to closed direct graph, unverified:
`blake2s_compress`, `blake2s_update`, `blake2s_final`, `fixup_bad_iret` and
`folio_copy`. Their complete caller closures remain unadmitted. The raw graph,
ledger snapshot, analysis and measurement are in the AVX folded run directory.
An initially incomplete graph read is retained separately; the completed
measurement reruns against the finished C++ output. The shared M2 report is
not overwritten.

The original stack failures, the failed lower-cost unroll control and LLVM
optimization diagnostics remain under `results/p-asm-avx-opt-probes-20261007/`
and `results/p-asm-blake-avx-tables-20261007/`. They are not successful batches.

**Previous compiler batch: `blake2s_compress_avx512` acquired a complete lifted
IR body; its first BPF code-generation attempt failed.** AVX moves, byte-to-dword extension, packed
arithmetic, dword rotation, extraction, two-table permutation and ternary
Boolean operations use scalar IR lanes. VEX/EVEX writes clear upper lanes;
legacy SSE writes retain them. Operand-size prefixes already represented by
the MC opcode are consumed; address-size and LOCK remain unsupported. The
lifter also removes unused SSA cycles from partial-register updates without
changing control flow or selecting unknown register values. Eleven compiler
diagnostics pass, including native AVX2 overlap/zeroing checks, REP word
copies, live-unknown rejection and bounded mathematical EVEX tests.

Two limitations are recorded in `results/p-asm-blake-avx-20261007/`:

- LLVM BPF code generation exceeds the stock 512-byte stack limit for the
  scalar permutation body. The limit is unchanged. Register allocation and
  constant-table/permutation optimization remain compiler work.
- The separate original AVX512 assembly oracle exits with `Illegal instruction`
  (status 132) in the canonical four-CPU KVM guest. This CPU exposes AVX2 and
  lacks AVX512. A same-function native/eBPF differential batch therefore cannot
  complete on this CPU. The original caller's CPU-feature predicates and P7
  FPU/preemption context remain part of its call contract; the unconditional
  private AVX fixture is not credited as a valid native entry.

Native code generated from the lifted IR executes in KVM and agrees with the
independent compression review on 1,024 cases. This checks the mathematical
instruction/CFG model, **not same-function native equivalence or BPF execution**.
No AVX admission or differential result is claimed. Prefix, live-state and
stack controls are retained separately under `results/p-asm-blake-avx-*-control-20261007/`.
The SSE control is rerun after these shared emitter changes in
`results/p-asm-blake-sse-regression-20261007/`: 1,024 native/eBPF KVM pairs,
zero differences, retained source-body records and canonical stock admission.
It is a repeated control, not additional coverage.

The emitted original source graph now contains seven added assembly bodies.
Using the committed M2 ledger at `fdaef268` and the four successful assembly
admissions, the **lane-local** barriers are:

| First structural barrier | Original graph | With seven assembly definitions |
| --- | ---: | ---: |
| No root IR body | 497 | 490 |
| Closure reaches unavailable body | 13,767 | 13,762 |
| Closure reaches unresolved indirect call | 1,271 | 1,271 |
| Closed direct graph, unverified | 5,848 | 5,856 |
| Confirmed closure-complete | 79 | **83** |

This batch releases **three additional existing functions** from unavailable
bodies: `blake2s_compress`, `blake2s_update` and `blake2s_final`. Each next reaches
**closed direct graph, unverified** in this original-graph join; admission of
both assembly branches and the original FPU/context/memory closure remains.
Most of the 355 original roots also reach other unavailable bodies. Across
all lane batches, five callers have made this transition, including the two
page/copy callers below. The headline is **83/21,462 (0.3867%)** in this
snapshot, with zero AVX admissions. Concurrent M2 commit `fdaef268` qualifies
the SSE assembly root and two ALPS roots; it does not admit these three C
callers. The emitted original-graph join and committed ledger snapshot are
retained in the raw run; the shared report is not overwritten.

**Completed SSE batch: the real `blake2s_compress_ssse3` assembly body is admitted
and executed as a BPF subprogram.** Local read-only ELF sections become shared
LLVM constants. SSE moves, packed integer arithmetic, shifts, unpacking and
byte/dword shuffles become scalar IR over overlapping vector-register state;
integer flags are preserved. Only supplied ABI bits are initially defined,
and SSA carries later definitions through loop joins. Aligned vector loads
require an existing alignment fact. These are opcode rules, with no
function-name cases or source-text matching.

The original pointer-equality round loop first failed stock admission:

```
156: (71) r1 = *(u8 *)(r1 +2)
invalid access to map value, value_size=160 off=162 size=1
```

LLVM ScalarEvolution computes exactly nine backedges (ten rounds). The generic
[constant-loop-count lowering](../../docs/idioms/constant-loop-counts.md)
expresses this exact count with a scalar induction variable, preserving all
body operations and their order. No runtime cap, verifier change, budget
increase or bytecode rewrite is involved. The failed object, 8,027-instruction
verifier log and LLVM analysis remain in `results/p-asm-blake-20261007/`.
The earlier stack failure and oracle-link failures remain separately named
controls. Typed GEPs let LLVM fold constant shuffle masks and stay within the
stock stack limit; the native diagnostic extractor now retains constant
initializers.

The completed batch is `results/p-asm-blake-counted-20261007/`. All **1,024
separate native/eBPF KVM cases match** the full 128-byte state and unchanged
256-byte source. Inputs cover one to four blocks, increments 0, 1, 64 and
UINT32_MAX, counter carry and both finalization fields. An independent bounded
Blake2s arithmetic review agrees. The optional LLVM-native diagnostic also
matches on all cases; it is not counted as an additional BPF result. Loaded
BTF function records retain the assembly body and driver. Canonical admission
uses Linux 7.1.8 `#10`, four CPUs, LLVM 18.1.3, and processes **19,861
instructions at the unchanged 1,000,000 limit**, max/total/peak states 4/65/62,
2,716 JIT bytes and two subprograms. Execution uses the separately identified
Linux `7.1.8-00269-gb809cfaaf37b-dirty #63` four-CPU test bed.

The latest **lane-local** join uses the original M2 graph and a saved snapshot
of 77 existing admissions, plus the four assembly admissions in this lane:

| First structural barrier | Original graph | With six assembly definitions |
| --- | ---: | ---: |
| No root IR body | 497 | 491 |
| Closure reaches unavailable body | 13,767 | 13,765 |
| Closure reaches unresolved indirect call | 1,271 | 1,271 |
| Closed direct graph, unverified | 5,850 | 5,854 |
| Confirmed closure-complete | 77 | **81** |

Headline: **81/21,462 (0.3774%)**, in the recorded private fixtures.
This batch adds one admitted assembly function and removes **zero additional
existing callers** from the unavailable-body barrier: the same 355 original
closures still reach `blake2s_compress_avx512`. The two earlier page/copy caller
transitions remain `folio_copy` and `fixup_bad_iret`, both closed direct graph,
unverified. The snapshot and emitted source graph are retained in the raw run.
SC's runtime bindings and other lanes' graph changes are outside this join;
the shared M2 headline is not overwritten.

Nine assembly-lifter diagnostic tests pass, including randomized byte shuffle
masks, packed carry, large shift counts, flag preservation, unbound vector
state and definitions across CFG joins. The constant-loop test additionally
checks effects on 256 host input sets and leaves symbolic and early-exit loops
unchanged. Host diagnostics are not additional kernel coverage.

**Page-copy batch: `copy_page` is admitted and executed as a real assembly
subprogram.** The lifter selects its empty REP_GOOD alternative from the
canonical guest's recorded feature bits, decodes REP MOVSQ, and emits a
512-element IR loop with the original register updates. Linux's ordinary C
ABI supplies DF=0. The separate native oracle links the original configured
object and applies the same binary alternative records before calling it;
its raw log records feature 112, two bytes of original code, zero replacement
bytes. All 1,024 paired cases match every destination and source byte (4 KiB
each). An independent array comparison also agrees. Loaded function records
retain `copy_page` and the driver. The exact object loads in the canonical
four-CPU guest: 19,995 processed instructions at the unchanged 1,000,000 limit,
max/total/peak states 4/195/195, 388 JIT bytes and two subprograms. The execution
test guest remains the separately identified `#63` test bed.

The C++ section reader now resolves relocatable alternative, exception and
jump-table fields with their target sections and PC32/PC64 relocations.
Alternative selection follows `alternative.c`: inverted features, the last
eligible replacement at a site, maximum original padding, and re-based
replacement branches. Unsupported direct-call alternatives and mutable
jump-label bindings remain open. Exception sites report their type/data and
recovery address; they are not silently discarded. REP MOVS/STOS have ordinary
IR memory semantics, including zero count, direction and preserved arithmetic
flags; they do **not** require KOperations merely because they use REP.
Fault recovery still requires the relevant context and operation semantics.

Direct assembly tail jumps now link to separately lifted bodies through the
current C argument registers. In the configured CPU vector, FSRM (580) is off:
`__memcpy` therefore retains its tail jump to `memcpy_orig`. Both bodies lift
from the object and occur in the full emitted source graph. This is compilation
evidence, not an admission of that memory closure. Ordinary assembly CALLs,
nonstandard tail ABIs and pointer-address byte comparisons remain open.


The configured `__memcpy` → `memcpy_orig` link reaches BPF code generation.
The native diagnostic generated from its lifted IR matches the original object
on 1,024 KVM cases (including the repeated page-copy control), with complete
4 KiB source/destination arrays. The eBPF object is **rejected before execution**:

```
110: (bc) w1 = w2
111: (ac) w1 ^= w0
R1 32-bit pointer arithmetic prohibited
```

This is the source/destination low-byte comparison in `memcpy_orig`, compiled
from CMP8rr; pointer bits have not yet been projected to scalar address data.
The stock test guest processes 20,021 instructions at the unchanged limit.
No eBPF differential result or admission is claimed for these copy bodies.
Raw: `results/p-asm-copy-tail-20261007/`. The initial unresolved-tail control
is retained in `results/p-asm-strings-20261007/`.

The new **lane-local** source-graph/admission join uses a saved snapshot of
M2's 73 admissions, the prior two population-count admissions and this page
copy admission. It includes the two compiled but unadmitted copy bodies:

| First structural barrier | Original graph | With five assembly definitions |
| --- | ---: | ---: |
| No root IR body | 497 | 492 |
| Closure reaches unavailable body | 13,767 | 13,765 |
| Closure reaches unresolved indirect call | 1,271 | 1,271 |
| Closed direct graph, unverified | 5,854 | 5,858 |
| Confirmed closure-complete | 73 | **76** |

Headline: **76/21,462 (0.3541%)**, in the recorded private fixtures.
Two existing image functions leave the unavailable-body barrier:
`folio_copy` and `fixup_bad_iret` both reach **closed direct graph, unverified**.
`folio_copy` still needs typed page/PFN-to-memory mapping, its original source
caller and its whole closure admitted. `fixup_bad_iret` still needs the P7
exception/return context, per-CPU stack fields and admission of its entire
memory-copy closure. Neither caller is credited as admitted. This join keeps
the original graph's static-call obligations: lane SC owns their binding
lowering and its separate measurement. The shared M2 headline is not rewritten.

Raw completed page batch and graph join: `results/p-asm-page-20261007/`.
`canonical-source-graph.tsv`, `m2-outcomes-snapshot.json` and
`closure-measurement.json` retain the counted definitions, barriers and
caller transitions. The compiler diagnostic suite for that batch had six tests,
including alternatives, REP byte order/direction and linked tail transfers;
host execution is not additional kernel coverage.

The census is complete for the original M2 missing-body set: **497 rows,
496 decoded extents, one zero-size symbol**. Source attribution is partial:
66 matching `.S` object candidates, 54 decoded but unattributed extents,
374 lane-SC bindings, two explicit IR aliases and one zero-size extent. See [CENSUS.md](CENSUS.md).
The reverse graph reproduces all 13,767 image roots behind the unavailable-body
barrier. Native bytes come from the pinned boot image, not the replaced
persistent `vmlinux`.

The C++ function lifter now decodes real ELF symbols with LLVM MC, resolves
internal PC32/PLT32 branches, constructs a CFG and emits register/condition-flag
state as LLVM IR promoted to SSA. Implemented operations cover scalar moves,
integer arithmetic, comparisons, shifts, conditional/unconditional branches,
ordinary loads/stores, address calculations, local register saves and returns.
It uses an existing declaration's C ABI or fixed-register constraints observed
in the original callers. A complete single CALL binds directly; callers with
alternatives or additional instructions retain their assembly obligations.
It retains the object's DWARF source location and emits debug signatures for
the recovered ABI.
Output goes through ordinary LLVM optimization, the existing component
subprogram pass, BPF code generation and libbpf stock admission.

**Population-count batch: two original assembly bodies admitted in one
canonical KVM program; 1,024 separate native/eBPF paired cases, zero differences.**
The independently computed population counts also agree on every case.
`__sw_hweight32` and `__sw_hweight64` remain real subprograms in the loaded
function records. Native Linux runs separately and the oracle links the
original configured `.S` object, without a rewritten implementation.
LLVM/Clang are 18.1.3. The canonical admission guest reports Linux 7.1.8,
`#10 SMP PREEMPT Tue Oct 6 18:08:32 UTC 2026`, four CPUs; its original image
and config are the M2 pin. Stock admission processes 99 instructions with the
unchanged 1,000,000-instruction limit. The separate execution test bed reports
`7.1.8-00269-gb809cfaaf37b-dirty #63` and is retained as such in raw output.

Re-running the emitted C++ source graph and joining the current 72-body M2
admission ledger gives this **lane-local measurement**, with the two newly
compiled assembly definitions included:

| First structural barrier | Before | After |
| --- | ---: | ---: |
| No root IR body | 497 | 495 |
| Closure reaches unavailable body | 13,767 | 13,767 |
| Closure reaches unresolved indirect call | 1,271 | 1,271 |
| Closed direct graph, unverified | 5,855 | 5,855 |
| Confirmed closure-complete | 72 | **74** |

The resulting headline is **74/21,462 (0.3448%)** in these private fixtures.
**Zero existing callers leave the unavailable-body barrier.** Both new helpers
have inline-assembly callers, rather than ordinary direct callers, in the
original M2 graph: 10 and 72 respectively. Neither their compilation nor their
leaf admission establishes those callers' execution contexts or closures.
The shared M2 report has not been rewritten by this lane; the emitted graph
and proposed admission join are retained for its next measurement. Concurrent
commit `53718c61` adds [typed static-call bindings](../../tools/componentizer/static_calls/README.md).
The table above uses the original M2 graph plus the two assembly definitions;
it does not measure that separate lowering or infer its caller admissions.

**Memory batch: `memcpy_orig` and `memset_orig` lift and reach BPF code generation,
but are not admitted.** After the existing component pass makes their debug
linkage match their private IR linkage, the stock verifier rejects
`memset_orig`'s destination alignment calculation:

```
126: (57) r4 &= 7
R4 bitwise operator &= on pointer prohibited
```

The caller supplies real map buffers and lengths 0–96; no source branch or
loop is replaced. An earlier retained control rejected the incorrectly global
pointer-returning BTF signature. Native code generated from the lifted IR
matches the original `.S` oracle on 1,024 KVM cases, including complete source
and destination byte arrays. This is an instruction/CFG diagnostic, **not an
eBPF differential result**. The memory batch changes no admitted closure or
shared headline. Scalar projection of pointer alignment and low address bytes,
then loop/memory-bound admission, remain compiler obligations.

Host diagnostics additionally compare flags, branches, a loop and memory state
with assembled fixture instructions on 2,192 input pairs and 129 loop counts.
They check direct fixed-register binding and reject a middle-of-instruction
branch, inconsistent save-stack joins, unresolved external relocations,
unbound incoming registers, wider reads of narrow input aliases and live
architecturally undefined flags. These are diagnostics rather than KVM kernel
coverage. Unbound state is never initialized to an invented zero. No verifier
semantics or budgets changed; no KOperation without its instruction semantics
and proof was introduced.

Remaining work is substantial. Function lifting selects configured ordinary
alternatives; exception recovery, direct-call alternatives and jump-label
bindings remain open. The first
failures and requirements are:

| Function/family | Observed first failure / required work |
| --- | --- |
| `copy_mc_enhanced_fast_string` (8,643 original closures) | Exception type/data 14 and recovery PC; faultable source/destination authority and machine-check context. REP MOVSB itself now has an IR loop meaning. No admission or caller improvement. |
| `memcpy` / `memset` / `memmove` | Configured alternative selection and C tail-transfer lowering are implemented; these families are not fully compiled. Pointer-byte comparisons/alignment, memory bounds, remaining register ABIs and whole-closure admission remain. REP MOVS/STOS use IR loops. Intrinsic callers remain separate obligations. |
| `blake2s_compress_avx512` / `blake2s_compress_ssse3` (355 original closures each) | Both bodies lift and pass private-fixture stock loads after constant-table folding. SSE has a same-function KVM differential result. The current CPU lacks AVX512 for the original AVX native oracle, so AVX remains outside the qualified count; original callers' FPU/context/memory closures remain open. |
| `csum_partial_copy_generic` | Exception type/data 3 at PC 80 to fixup PC 460; faultable memory authority, carry/rotate opcodes and prefetch semantics remain. |
| `copy_to_nontemporal` | Exception type/data 3 at PC 16; non-temporal stores, SFENCE and fault recovery semantics remain. |
| `rdmsr_safe_regs` / `wrmsr_safe_regs` | Exception type/data 1 at PC 34; per-opcode RDMSR/WRMSR authority and execution context remain. |
| `__clear_pages_unrolled` | Caller's AX operand is narrow; its wider store read needs the caller's actual materialization facts. No invented high bits. |
| `copy_page_regs` | Register ABI from assembly callers; ordinary copy computation plus prefetch instruction semantics. |
| `rep_movs_alternative` / `rep_stos_alternative` | Register tuples, alternatives, exception recovery and REP instruction semantics. |
| `__switch_to_asm` | Configured alternatives decoded; external `__switch_to` transfer, P7 task context, typed saved stack/register state, GS per-CPU fields and architectural SP changes remain. |
| `asm_load_gs_index` | Exception type/data 1 at PC 3; GS/segment state and the applicable P7 execution context. |
| `clear_bhb_loop` | Assembly CALL needs linked register ABI; architectural stack and speculation-barrier semantics. |
| `write_ibpb` / `native_save_fl` | Per-opcode WRMSR / flag-state instruction proofs and typed execution context. |
| Syscall, exception, IRQ/NMI entry and return-to-user code | P7/P8 context records and single-instruction operations for entry/return, interrupt state, segment/control registers and stack transitions. Many are ELF code labels outside the STT_FUNC headline denominator. |
| Startup/PI code | Boot context, page-table/control-register operations and complete code-symbol/source attribution. |
| `__SCT__*` bindings | Lane SC; excluded from assembly lifting under design commit `3ccb12e3`. |

These requirements do not add an entry mechanism, context-switch mechanism,
native binding or fallback outside the design. Remaining SIMD/crypto opcode semantics,
general assembly calls, mutable/external data relocations, complete source attribution
and all-eBPF bootstrap also remain open.

Raw census/compiler/graph/controls: `results/p-asm-files-20261007/`.
Final successful batch: `results/p-asm-weights-final-20261007/`.
Memory diagnostic/rejection: `results/p-asm-memory-20261007/`.
The initial BTF failure, inlined control and global-BTF/mask controls remain in
their separately named `results/p-asm-*-20261007/` directories. All are
untracked. Reproduction commands and tools are in [README.md](README.md).

Highest-ranked open-body probes with the configured feature vector and explicit
exception records: `results/p-asm-lifter-sections-20261007/open-*.json` and
`open-commands.json`. The zero-size/unattributed extents still need their real
symbol/source and ABI attribution; no guessed C prototype is used to lift them.
The page observation-loop codegen failure and interrupted serial-only control
remain in `results/p-asm-page-codegen-control-20261007/` and
`results/p-asm-page-serial-control-20261007/`. Neither is counted as a result.
