# Counted backward movement admitted; fewer processed instructions meant more states

The [PX2 bidirectional-cursor prototype](../../experiments/proto/bpf-loop-bidirectional-cursor/README.md)
captures a visit count masked to 0–255 and a forward/backward direction.
One loop starts at zero or 255 and updates a signed index by +1 or -1;
another computes `reverse ? 255 - step : step`. Both advance an independent
visit counter by one, visit the same records in the same order and cannot
wrap. The final cursor update remains in 0–255. This is an originally
counted source operation; no arbitrary cap is introduced.

Clang 18.1.3/LLVM 18 BPF v3 retains a masked scalar index in both forms.
The cursor has one 32-bit index and a four-byte signed step spilled at stack
offset -8. Ordinal indexing becomes two 32-bit indices, rising from zero
and falling from 255, selected each visit using a spilled eight-byte direction.
Both mask to 255 before multiply-by-24 address calculation. Both entry stack
frames are eight bytes. Each optimized IR entry has one switch and three
conditional branches, while ELF/JIT has 12 versus 11 conditionals. Both
entries call the same eight shared recurrence functions with volatile writes.

One one-vCPU KVM guest boots unchanged canonical Linux 7.1.8 #10. Both stock
loads admit. All 4,096 BPF and 4,096 separately run native C checks match
2,048 single-step recurrence oracle cases: every visit count 0–255, both
directions, recurrence counts 0/112 and dominant targets 0/7. Each build
includes 2,048 backward checks (2,040 positive counts) and 16 empty checks.
Inputs, count and direction stay unchanged. Empty cases retain zero sum and
all-ones observed. Bounded snapshots do not prove every store, fault,
concurrency or Linux behavior.

| Form | Loaded slots / JIT bytes | Entry JIT bytes | Processed / total / peak states | Maximum states per instruction | Entry stack bytes |
|---|---:|---:|---:|---:|---:|
| Incremented cursor | 656 / 3,883 | 339 | 98,411 / 4,749 / 252 | 37 | 8 |
| Index from iteration | 654 / 3,877 | 333 | 72,945 / 5,085 / 278 | 29 | 8 |

Ordinal indexing saves two loaded slots, six JIT bytes and 25,466 processed
instructions, but total states grow by 336 and peak states by 26. Maximum
states per instruction falls by eight. Neither reaches the unchanged
1,000,000 processed limit. JIT pushes/pops/leave stay 5/4/1; all eight body
stack frames are zero. Native entries are 272 versus 284 bytes. No timing
or individual pruning mechanism is established.

For count-112/hot0 at 64 visits, forward/backward sums both equal
`5960609723937284600`, but final observed values are `8047654209843178735`
and `2727370782368878341`. A sum-only comparison would miss this actual
ordering difference. Both forms are checked against the requested direction's
sum and observed value; equal complete-block sums do not establish equal
ordered effects.

The stock verifier handles this captured backward movement with a separate
termination counter and explicit index bounds. Generated index/spill forms
change proof work differently from state population. This is no general
Linux lowering, speed result or WK gain; starts and stride semantics differ
from the preceding prototype, so cross-prototype counters cannot isolate
direction alone. No kernel, budget or bytecode rewrite is involved.
[AGENTS.md](../../AGENTS.md) and [design P3/P4/P6](../design.md) own current
requirements.

The analysis cites raw `results/proto-bpf-loop-bidirectional-cursor-20261010/`,
retaining compressed KVM output, stock logs, compiler IR, executed sources,
public code dumps and generated work. Its adjacent 16 CSVs total 396,398
bytes, including verdicts, pair differences and every bounded match/input/order.
All seven executed sources match the published snapshots.
