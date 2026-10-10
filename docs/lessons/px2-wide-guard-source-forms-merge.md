# Separate wide-count tests and a decrement range test compiled identically

The [PX2 wide guard-form prototype](../../experiments/proto/bpf-loop-wide-guard-form/README.md)
compares two ordinary C predicates at bounds 31/32/33. Both capture
`unsigned long records = data.records & 255` once. The first returns
zero separately for `records > bound` and `records == 0`; the second
returns zero for `records - 1 >= bound`. Unsigned subtraction wraps at
zero, making the predicates equal for every captured value. Both visit
exactly the requested count otherwise. Guard form is the only paired
source change; eight shared recurrence bodies, volatile writes and
per-visit forward/backward circular steps stay the same. These guards
are a fixture contract, not work caps proposed for Linux.

Ordinary Clang 18.1.3/LLVM 18 BPF v3 merges the two forms. At each bound,
the full unlinked entry bytes and all 12 relocation records match.
Each entry is 536 bytes, 67 slots and 63 instructions, with 11
conditionals and eight direct calls in the same order. Both become
`r7 &= 255`, a copy to `r1`, subtract `bound + 1`, then an unsigned
comparison against `-bound`. The loop backedge compares `w8 < w7`.
All 14 LLVM-reported BPF frames are zero. Source notation therefore
did not supply different code to study. A code comparison prevents
attributing a verifier result to a source distinction that disappeared.

One one-vCPU KVM guest boots unchanged canonical Linux 7.1.8 #10.
Both forms admit at bounds 31/32, processing respectively 976,420 and
924,191 instructions. Total states are 30,512/29,518, peak 493/451 and
maximum states per instruction 50/53. Both forms reject at bound 33
with load `rc=-7`, `errno=7` (E2BIG), first reporting:

```text
BPF program is too large. Processed 1000001 insn
```

The unchanged limit is 1,000,000 processed instructions. Both stopped
rejections have 31,881 total states, 425 peak and maximum 61. All paired
counter deltas are zero; rejected counters are not completed costs.
Neither rejected entry executes as BPF or provides public loaded/JIT
measurements. Each admitted closure has 659 translated slots and 3,872
JIT bytes, including a 328-byte entry. Equal lengths do not assert
equal loaded/JIT bytes; map addresses and call bindings vary.

Successful logs contain only final statistics, 178 bytes each. Both
bound-33 rejection traces show scalar-copy/constant-offset tracking
propagating the guard to `r7` range 1–33, and the first loop branch
retaining maximum 33. This confirms that retaining the count range
still leaves this branching walk unaffordable at 33. Missing success
trace fields are unavailable observations, not claims that no state
was explored. No budget or verifier changes are made.

All 2,080 admitted BPF checks and 3,168 separate native checks match
an independent single-step recurrence oracle. Every valid count per
variant runs with four command patterns, two recurrence counts and
two dominant targets. Actual inputs, permutations and commands are
retained. The 64 BPF and 96 native empty checks preserve zero sum and
the all-ones observed sentinel. Snapshots also check unchanged inputs,
count and commands; they do not prove every volatile store, fault,
concurrent mutation or Linux behavior. Above-bound return behavior
and cycles are unmeasured; native entries are each 289 bytes.

This answers a compiler fact about these exact forms and toolchain;
it is not a generic lowering, WK gain or proof of a global admission
threshold. A next control can study countdown progress while retaining
the full visit count, command order and circular cursor semantics.
[AGENTS.md](../../AGENTS.md) and [design](../design.md) own current rules.

The README analyzes raw `results/proto-bpf-loop-wide-guard-form-20261010/`,
retaining 115 gzip files (4,157,402 bytes), including seven executed source
snapshots, KVM output, complete stock logs, public code and generated work.
Its 18 adjacent CSVs total 463,144 bytes.
[code.csv](../../experiments/proto/bpf-loop-wide-guard-form/code.csv)
records complete paired entry/relocation equality;
[admission.csv](../../experiments/proto/bpf-loop-wide-guard-form/admission.csv)
preserves all six verdicts and counters;
[guard-code.csv](../../experiments/proto/bpf-loop-wide-guard-form/guard-code.csv)
preserves the emitted guards and available verifier state lines.
The separate post-run inspection script has a matching raw snapshot.
