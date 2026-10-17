# A bounded extent admitted the unchanged core bitmap scan

One stock KVM guest made six load attempts: three admitted and three rejected.
No entry was attached or executed. The diagnostic separates a missing caller
extent from a necessary loop-shape change in the actual `_find_next_bit` body.
Neither independent global admits, and no WK admission gain is claimed.

## Selected source and premise

The saved WK `20261011T002309Z` row identifies prepared ID 15270 as
`_find_next_bit`, with 110 body instruction slots and a named infinite-loop
rejection. Its cached compilation originated in WK `20261010T222602Z`;
its whole-load verdict originated in WK `20261010T201109Z/73.tar.gz`.
`wk.csv` keeps the source row distinct from this prototype's fresh loads.
The row also carries separate historical own-body evidence from a caller;
those historical instruction positions are not fresh prototype positions.

Input is the 8,396-byte selected lowered module
`results/wk-20261011T002309Z/units/15270.bc.gz`. Only this unit is compiled.
The existing frozen WK driver adds a load-only syscall entry using canonical
BTF read in place. Its binary and the selected input are saved compressed;
this is not a build against the current dirty product files. The input still
contains the real readonly word-load helper and the lowered bit-scan arithmetic.
No native provider, stub or suppressed memory operation replaces that work.

Linux's `FIND_NEXT_BIT` in `lib/find_bit.c` first checks `start < nbits`, masks
the initial word, and then advances the word index until a nonzero word or
`(idx + 1) * 64 >= nbits`. The lowered loop retains that increment, a left
shift by six and an unsigned comparison. A full-width shift discards high
bits; an unrestricted scalar domain does not itself supply a small increasing
word bound. This observation is about the diagnostic scalar domain, not
about a valid Linux object with an arbitrarily large backing bitmap.

For bounded controls only, `shape.cpp` changes the artificial caller's bit
count to `nbits % 513`, establishing 0–512. It leaves `start` unrestricted.
The source's existing initial comparison establishes a useful starting range
on paths that read words. At most eight loop-header visits are possible in
this bounded contract: the first word is read before the loop, and an empty
512-bit bitmap reaches its final extent check at index eight. No unsigned
multiply/shift wrap occurs within that domain.

The physical root ABI is `nbits`, `start`, and a readonly scalar-tail pointer
carrying the bitmap's address bits. The entry uses a mutable eight-byte map
value for that tail. It does not construct a valid live bitmap, bounds/lifetime
contract or kernel caller; it must not execute. The synthetic numeric extent
is an experimental premise, not an inferred fact about every source caller.

## Code shapes and stock results

All first four roots have exactly equal emitted function bytes and one
natural loop. Object 4 uses LLVM loop-simplify, LCSSA and induction-variable
cleanup; its IR grows from 10 blocks/97 instructions to 13/102, but its emitted
body is also byte-identical to the baseline. Object 5 unfolds eight visits,
retaining early exits and exit values. LLVM LoopInfo reports zero natural
loops, 24 blocks and 181 IR instructions. Retained `llvm.loop` annotations
on forward branches are not evidence of remaining cycles.

| Object | Verification | Caller nbits | Loop change | Body slots | Stack bytes | Result | Processed | Total / peak states |
| --- | --- | --- | --- | ---: | ---: | --- | ---: | ---: |
| 0 | Independent global | Unknown u64 | None | 110 | 16 | Infinite loop, insn 41 | 243 | 22 / 22 |
| 1 | Independent global | 0–512 | None | 110 | 16 | Infinite loop, insn 42 | 244 | 22 / 22 |
| 2 | Static, caller context | Unknown u64 | None | 110 | 16 | Infinite loop, insn 41 | 255 | 23 / 23 |
| 3 | Static, caller context | 0–512 | None | 110 | 16 | Admitted | 344 | 28 / 28 |
| 4 | Static, caller context | 0–512 | Induction cleanup | 110 | 16 | Admitted | 344 | 28 / 28 |
| 5 | Static, caller context | 0–512 | Unfold eight visits | 220 | 8 | Admitted | 340 | 28 / 28 |

These statistics summarize the whole load, not isolated root work. Maximum
states per instruction are three except for object 5 (one); all have
`mark_read 0`. Rejections return `-EINVAL` long before the unchanged 1,000,000
processed-instruction budget. No jump or instruction budget is reached.
The exact named rejection is retained in `admission.csv` and each raw log.

BTF identifies globals 0/1 and static roots 2–5. Level-two logs show independent
root checks only for 0/1; neither succeeds. Each admitted load finishes caller
context and independently validates the actual read helper. Its two globals
are the entry and that helper. All 18 emitted BTF FUNC records are in
`btf.csv`; no libbpf BTF fallback occurred.

Rejected load counts are emitted slots (122, 123, 122). Admitted kernel
translated counts are 120, 120, 221. Those include entry/helper work and differ
from root body slots. `errno=22` saved after `rc=0` is stale process errno, not
a successful-load error. The measurement loader returns zero after recording
both admission and rejection.

## What the comparison resolves

A missing caller extent is sufficient to explain this scoped admission
change: the unchanged loop admits once its caller supplies the bounded range.
Ordinary induction cleanup adds no emitted-code or proof-work benefit here.
Eight-visit unfolding doubles root slots for four fewer processed instructions,
with unchanged total states; its smaller LLVM stack does not establish a
runtime saving. No timing or source execution was measured.

The independent global with the very same caller bound remains rejected.
Splitting into independently verified functions still needs a sound contract
that survives the boundary. The prototype does not transport such a contract,
prove all caller extents, or justify imposing a 512-bit cap on Linux. The
unfolding bound applies only to the bounded diagnostic, never to unrestricted
Linux inputs or an independently verified unrestricted global. Its generic
C++ cloning mechanism takes the established bound as a manual experimental
premise; automatic source recognition and general refinement remain open.

## Retained attempts and execution evidence

Raw root: `results/proto-bitmap-word-loop-20261011/`.
The initial host `5-unfold.log.gz` aborts (-6) because an exit PHI needs a
parameter defined outside the loop; the cloner's mapping contains only cloned
loop definitions. No guest starts in that attempt. Corrected `unfold.cpp`
identity-maps function arguments and definitions outside the loop before
mapping exit values. It retains cloned carried values and their exit edges.
`initial-work.tar.gz`, initial source snapshots and logs preserve the failure.
`retry/` contains the corrected build, six verified modules, objects, IR,
disassemblies, stack reports, exact executed sources and the one KVM run.

The guest uses `-enable-kvm`, one vCPU and 4 GiB with canonical image
`/workspaces/canonical/20261006-2d3e88d9f/image.bzImage`. Its banner is stock
Linux 7.1.8 #10 SMP PREEMPT, built 2026-10-06 18:08:32 UTC. LLVM/Clang is
18.1.3, targeting BPF v3; the C++ loader uses libbpf's C API and canonical
`libbpf-current-cc0b.a`. The loader only opens, loads and reads program info.
The 256 MiB level-two diagnostic buffer never fills: logs are 98,641; 98,839;
109,625; 143,163; 143,163; and 142,814 bytes. No verifier semantics, budgets,
kernel source or product source changes.

Primary guest evidence: `retry/qemu-command.json.gz`, `retry/serial.log.gz`,
`retry/guest-output.tar.gz`, and `retry/loads/{0..5}.{json,verifier,libbpf}.gz`.
Host inspector output records real natural loops, and the BTF inspector reads
actual emitted linkage. Six adjacent CSV extracts total 3,197 bytes, each
below 1 MB: admission, shape, BTF, attempts, guest and selected WK row.
All attempts under this raw root are covered here. Only byte-matched scratch
is retired after this analysis and the tables are pushed; compressed raw,
including the failed host attempt, remains retained. No whole-image batch.
