# Replacing a two-function BusyBox component

The ChaCha group contains Linux's exported `chacha_block_generic` and its
`chacha_permute` helper. This step applies the compiled runtime to two more
BusyBox-executed functions, retaining one 64-byte state object across group
replacement. Separate native/eBPF KVM guests both pass: eight replacements,
144 requests, 288 calls to each member, eight held requests and eight
registration rollbacks per guest, with zero failures. Live kernel routing
and WK's new open-boundary total
remain separate, unmeasured obligations.

## Selection and stage boundary

WK's completed `20261013T184705Z` worklist records both bodies admitted and
both trace paths closed. The canonical BusyBox trace records 46 calls to each
from `lib/crypto/chacha-block-generic.c`. The focused prepared-IR selection
contains IDs 15415 and 15416, a direct block-to-permutation edge, no indirect
calls, and no native callees. The block's assembly entry is its empty compiler
barrier for clearing temporary state; no instruction KOperation is added.
The export, complete pointer-free record and direct helper edge make this a
small group with real Linux callers and state that visibly progresses.

The [open-boundary handoff](../../../experiments/wk-busybox-open/README.md) includes both as
previously admitted measurement sources. Its new 1,012-function measurement
is still pending at selection. This experiment neither supplies that result
nor adds two to its numerator. Unlike a group that needs the newly registered
native frontier, these two bodies have a complete eBPF call closure. There
are zero Linux native imports in their emitted providers. Existing runtime
L1 calls keep their registered contracts. No native implementation substitutes
for either source body in the compiled arm.

## Loading, typed linking and caller context

[run_chacha.py](run_chacha.py) reads only the selected bodies from prepared IR
and independently selects their original native bodies from canonical IR.
It joins each pair with LLVM, preserving bodies and calls. The existing C++
export-ABI tool retains the original optimized private calling convention
behind a C wrapper. Version 2 uses ordinary O3 optimization. Both versions
pass through the retained project compiler pipeline; all compiler identities
and stages are in the context CSV and compressed record.

The C entry uses public deterministic test words, runs the original block
function twice and returns all 128 output bytes plus the complete state. The
original block calls the original permutation and advances the 32-bit counter.
The entry checks the source's documented 12-or-20-round domain. It can pause
between the two blocks to expose a partially completed request during loading
and attempted publication. The pause is test input, outside the Linux bodies.

The first guest exposed an incorrect packaging assumption: a global scalar
argument does not inherit the entry's range check. The unrestricted global
form exceeds the unchanged verifier budget. The final packaging first checks
the separately emitted symbol, BTF prototype and type-version contracts with
the existing C++ linker, then uses LLVM linking and internalization to retain
the entire source closure as static subprograms of the checked entry. The
existing subprogram pass normalizes their physical parameter descriptions.
No source loop, round count, call or memory operation is truncated or replaced.
The verifier sees the complete bodies and the actual guarded caller context.
These are caller-context admissions, not new independently callable global
exports with an unrestricted round argument.

The first caller-context attempt still fails: emitted IR reloads `rounds`
after the first source call and pause, then supplies that unchecked value to
the second block. The final C entry captures the scalar once, validates it,
and uses the same value twice. The extractor checks both actual call operands.
This repairs input validation at the entry, without changing either Linux body.

One final BPF object per version contains the entry and both Linux members.
Their calls are direct; source bodies have no switching lookup, counter or
runtime-owner call. The compiled C runtime owns the load syscall, descriptor
references, type-compatible selection, entry registrations, entry accounting,
drain, publication, rollback and removal. C++ only prepares ELF/BTF/maps and
transports commands; Python only builds and reports. The original algorithm
runs natively only in the separate oracle guest.

## In-flight replacement and effects

Eight trials alternate the two versions. Each first executes sixteen ordinary
requests across both entry slots. A real old-version request then runs its
first block, stops with the counter advanced once, and retains its entry
record. The candidate is loaded while that request remains active. Closing
entry admission makes new entry, drain, publication and old retirement refuse.
The old request resumes and runs its second block in the same old object;
only its actual return releases the entry record and permits a fresh drain.

The candidate's second registration is deliberately given a stale predecessor.
Publication applies its first registration, rejects the second and reverses
the first. The complete registry and current source state remain unchanged,
the old binding remains selected, and admission stays closed. A rebuilt ledger
and fresh drain permit publication of both new entries together. New-version
work then runs before old code is closed. `F_GETFD` confirms the actual old
descriptor is closed. Every replacement shares the same actual state map;
final removal clears both entry cells.

The ledger covers these two runtime entries. Neither Linux source function
registers callbacks, timers, work items or operations tables. This result does
not establish discovery of such source registration idioms. The type layout
is unchanged; migration and rollback for a changed ChaCha layout are not
measured in this step.

## Attempts and evidence

All raw roots are retained with compressed commands, compiler inputs, objects,
verifier logs and guest output:

- `results/rt-chacha-select-20261014-01/`: two-body prepared selection only.
- `results/rt-chacha-group-20261014-01/`: host linking correctly refuses
  ambiguous `chacha_state`. The wrapper omitted Linux's `u32` typedef layer.
  Matching the original declaration repairs the type description without
  changing the BTF comparison.
- `results/rt-chacha-group-20261014-02/`: typed linking passes, then C++ rejects
  an unqualified struct name hidden by its global declaration. Explicit
  `struct` tags repair the controller; no guest runs.
- `results/rt-chacha-group-20261014-03/`: one native-oracle guest attempts its
  first real BPF load, before source execution. The syscall returns `ENOSPC`
  with a rotated 16 MiB diagnostic ending in **1,000,001 processed instructions,
  limit 1,000,000**. The compiler had exposed unrestricted global round-count
  checks. No differential execution or switch is claimed for this attempt.
- `results/rt-chacha-group-20261014-04/`: one native guest attempts the first
  static-context load and reaches the same terminal verifier limit before
  execution. Emitted IR retains the unchecked second scalar reload. It is
  repaired by capturing and validating the operation scalar once.
- `results/rt-chacha-group-20261014-05/`: final caller-context build and separate
  native/eBPF differential. Final counts and timings are extracted below.

Canonical IR, BTF and images are read in place. No whole-image batch, new
KOperation, native-set entry, kernel change, custom verifier or budget change
is involved. The L1 image is P's open-boundary image, SHA256
`2922b6f3174a5d65008254680fb89734b263aea6ae45e0da4f019677cf5c357a`.
The actual resolved libbpf archive and hash are recorded separately. The
four-vCPU, 1 GiB guests run sequentially through the owned KVM transport.

## Measurement scope

`extract_chacha.py` compares every output byte, retained state byte and complete
owner/ledger prefix between the two guests, normalizing only descriptor values
in that prefix. Actual program IDs, map IDs, load work and timings are separate
extracts. It also checks all per-request counter transitions, wrap, held partial
progress, failed-publication preservation, publication and final removal.

The [17 CSV extracts](chacha-group-results.csv) are each at most 123,232 bytes.
Sixteen comparisons pass, including four complete native/eBPF histories and
six unchanged source-provider/runtime executable comparisons against the two
failed KVM preparations. Captured final sources match the delivered code.
Each guest loads nine distinct program IDs and keeps one actual state map;
there are 49 expected lifecycle refusals, 34 complete owner observations,
144 full request observations and eight held-progress records. Both source
versions process **14,013** verifier instructions, with **776/775** instruction
slots and four function records. The runtime owner processes **4,990**.
Every recorded limit remains **1,000,000**. The original unsigned counter
wraps once and finishes at 284; its other fifteen words remain unchanged.

The image reports Linux 7.1.8 #6, Clang/LLD 18.1.3. Final timing medians are:

| Operation | Native oracle | Compiled runtime |
|---|---:|---:|
| Prepare, load and select | 324.815 ms | 281.426 ms |
| Successful publication | 24.045 us | 6.995 us |
| Old retirement | 98.155 us | 94.136 us |
| Closed entry through publication | 341.100 us | 543.310 us |
| Ordinary two-block request | 25.745 us | 2.930 us |

The closed interval excludes earlier candidate preparation and includes held
return, observations, an intentional publication failure and retry. It is not
total downtime or the cost of an unfaulted switch. Kernel traces record 5,199
native-guest and 5,020 compiled-guest calls to the original kernel export.

Publication timings include management transport. Ordinary timings include
clocks, scheduling and `BPF_PROG_TEST_RUN` in the compiled arm, while the native
arm calls the native entry directly. They do not isolate instruction cost or
establish a speed ranking or latency bound. Inspection of complete source
providers and direct calls supports the narrower absence of added switching
work inside the Linux source bodies.

The BusyBox producer runs 128 acknowledged workload iterations in each guest.
Kernel ftrace observations refer to original native kernel activity during
that workload. The replaceable group is privately exercised alongside it;
no live Linux route is replaced. Privately exercised BusyBox originals grow
from five to seven. Live BusyBox replacement remains zero, and the 80% target
is not advanced by counting these fixtures as live routes. Complete real
caller/object/reference discovery, a changed ChaCha layout, source effect
integration and kernel-wide execution-context quiescence remain open. These
finite histories are execution evidence, not a proof for all schedules.
