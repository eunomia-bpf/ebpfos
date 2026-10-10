# A captured loop bound compiled to the prechecked inequality exit

The [PX2 captured-bound prototype](../../experiments/proto/bpf-loop-captured-bound/README.md)
compared three ordinary C forms in one stock KVM run. Each captures
`records = data.records & 255` and returns zero for an empty length before
the loop. Two use a constant 256-iteration bound with `i >= records` or
`i == records` exits; the third directly uses `i < records` as its bound.
The captured length cannot change and the index advances by one. Those
facts make these fixture operations equivalent, not arbitrary Linux loops.

Clang 18.1.3/LLVM 18 BPF v3 emits identical unlinked bytes and relocation
records for the captured bound and inequality exit. They use an incrementing
index and less-than backedge. Equality instead becomes a countdown with a
nonzero backedge test. All retain the zero-entry check and the same eight
calls in the same order. The optimized inequality IR has four conditional
branches, while direct bound and equality have three; the extra branch is
absent after ordinary code generation. An IR branch count did not establish
a bytecode difference.

Only unhinted target-0 guard dispatch and inline eight-step recurrence
bodies with volatile writes are studied; body IR compiles once. Shared
bodies, probability hints and runtime timings are outside this question.
One one-vCPU KVM guest boots unchanged canonical Linux 7.1.8 #10. All three
stock loads admit; 3,072 BPF and 3,072 separately run native C checks match
1,024 independent single-step oracle cases. Every length 0–255 is checked
for counts 0/112 and dominant targets 0/7. Twelve empty checks in each
group retain zero sum, all-ones observed and unchanged inputs/length.
These bounded final snapshots do not prove every store, fault, concurrent
observation or Linux-function behavior. No verifier budget changes.

| Form | ELF / loaded entry slots | Complete loaded slots / JIT bytes | Entry JIT bytes | Processed / total / peak states |
|---|---:|---:|---:|---:|
| Inequality exit | 50 / 50 | 642 / 3,804 | 260 | 39,641 / 2,410 / 238 |
| Equality exit | 47 / 47 | 639 / 3,788 | 244 | 39,638 / 2,410 / 238 |
| Captured bound | 50 / 50 | 642 / 3,804 | 260 | 39,641 / 2,410 / 238 |

Equality saves three loaded slots, 16 JIT bytes and three processed
instructions. Maximum states per instruction remain 37 in all forms;
total and peak states match. Each JIT entry has ten conditionals, eight
calls and pushes/pops/leave 5/4/1. All 11 LLVM-reported BPF stack frames
remain zero bytes. Native entries are each 246 bytes with eight calls and
ten conditionals. No load reaches the unchanged 1,000,000 processed limit.
Unlinked byte equality does not assert equality of loaded map IDs/addresses
or JIT bytes; these counters do not measure verifier time, memory use or
execution speed.

The direct bound converges with the prechecked inequality exit, while
equality keeps a different induction variable. Different optimized IR can
converge before stock verification, and equal state counts need not imply
equal text or processed work. This extends the
[explicit-zero measurement](px2-explicit-zero-loop-precheck.md); it is a
compiler fact, not a generic lowering rule or WK admission gain.
[AGENTS.md](../../AGENTS.md) and [design P3/P4/P6](../design.md) own the
current requirements.

The prototype analysis cites raw `results/proto-bpf-loop-captured-bound-20261010/`,
retaining compressed KVM output, verifier logs, compiler IR, source
snapshots and public code dumps. Its adjacent 16 CSVs total 235,822 bytes,
including all verdicts, three pair comparisons and every bounded match
and input order. The seven executed sources match the published snapshots.
