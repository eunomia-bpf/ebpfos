# P status (2026-10-05)

- Lane: C++ LLVM x86 instruction lifting and resumable loop splitting.
- Latest: byte/word MOV memory stores bind constraints, decode LLVM MC opcodes,
  and become volatile LLVM stores. GS keeps helper 154's per-CPU BTF proof.
  Two exact GS byte/word template rules retired; native fixtures retained.
- Paired 994-root R 6dff/cabd producer: **764 -> 764 compiled (+0),
  19 -> 19 stock admitted (+0), 19 bound together, observed running 17 -> 16**.
  No compiler-attributed running change: unchanged kernfs_active was uncalled;
  clean running equals R's baseline 16. All prior verdicts/admitted objects match.
- 763 prior objects byte-identical; the other's instructions/relocations match.
  Both KVM exits zero; 17 exercised, 2,703 compiled calls, 17 existing sigaction
  fallbacks, BusyBox output equal / first divergence -1. No new root unblocked.
- Native checks: 1.6 million comparisons per current/frozen/combined invocation;
  900,000 MOV and 600,000 GS regressions. LLVM verify/BPF emission pass.
- Census: 31 sites / 29 roots. rcu_core clears MOV8mr then retains 3 CLI / 3 STI.
  Other residue: FNINIT, AX/RSP/CX, stack and two entry ABI failures; Q/U handoff.
- Summary `x86-narrow-move.md`; raw `results/p-narrow-mov-20261005.tar.gz`.
  Current objects compressed; completed guests/functions and old archive retired.
  One P kernel fixture build retained; no images/large IR in raw results.
- Prior dynamic GS landing c007f949: 751 -> 764 compiled, 19 admitted;
  observed running 17 (coverage), no compiler running gain. `x86-dynamic-gs.md`.
- Loops work: one natural scalar retry loop, integer/void result, scalar/aggregate
  PHIs, snapshots, affine argument-pointer offsets; <=64 iterations / 64 bytes.
  Source effects/prelude initialize once; numeric iterators cover proven bounds.
  Large-bound paired 5ed result: 12 -> 13 admitted, 11 -> 12 running (name_to_int).
- Open: nested/multiple resumable loops, loaded/non-affine persistent pointers,
  live borrowed stack, oversized frames and resource scopes across yields.
  Next: typed persistent-pointer state for tree walks and R's next completed pin.
- Removed product Python generators are neither restored nor called.
  No verifier semantics/budget changes, custom JIT/interpreter or bytecode hiding.
