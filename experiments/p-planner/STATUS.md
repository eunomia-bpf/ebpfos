# P status (2026-10-06)

- Lane: C++ LLVM opcode lifting and resumable loop splitting.
- New step: MC-bound local PUSHF64/POP64r + CLI + IF-guarded STI regions
  become stock bpf_local_irq_save/restore with verifier-tracked stack token.
- Complete scope required; no exported flags, unmatched exits, directives,
  extra instructions or differing join-PHI values. No kernel/verifier change.
- Four native-template builds / LLVM+BPF checks; 400,000 host state-model
  cases; seven exclusions. CLI/STI userspace execution is not claimed.
- Matching 992-root cut, IRQ-only patch on R 4b8b168e:
  **768/22/21 -> 778/22/21** compiled / admitted+bound / clean running.
- All 768 existing objects identical, admitted set unchanged; no new root
  admitted or executed. Ten codegen blockers move to stock load rejections.
- 13 roots / 15 regions; three still fail segment/architecture asm or stack.
- New load failures: six native permissions, cpumask offset, nullable memory,
  scalar expected FP, one kfunc-count limit. Limits remain unchanged.
- Candidate: 22 bound together / 21 running / 5,054 calls / zero fallback;
  control 4,973 calls. Coverage variation earns no compiler credit.
- Native BusyBox equal, workload passes, all completed candidate KVM exits0;
  four-vCPU/2-GiB guests hold shared lock. LLVM18.1.3 / Linux7.1.8 / c850.
- Raw: results/p-next-20261006.tar.gz; summary irq-regions.md.
- Earlier graph/PAUSE: 77dd9c18, matching 981-root pair
  755/23/20 -> 755/24/22; attributable +1 admission/+1 running.
  That change is excluded from the IRQ-only causal comparison.
- Graph checkpoints: shared 64-backedge budget, <=64-byte frame;
  native BTF readonly pointer snapshots, prelude once, publish only on finish.
- Writable tree pointers still need persistent typed authority; no fabricated
  write/trusted cast or resource scope crossing a yield.
- New assigned 109 "terminal" cases are 39 atomic /70 store endpoints;
  zero missing-exit diagnostics. Silent L1 field-write denials need authority.
- Reporter distinguishes endpoints; 58 tests and complete KVM-log replay pass.
- Raw: results/p-terminal-20261006.tar.gz; TERMINAL-ENDPOINTS.md.
- Latest R: 768 compiled /22 admitted /20 running; this step changes 0/0/0.
- 6531 matching rebuild pending; its retained-object projection is 758/22.
- Earlier residue: BTF-less callback CLI and four runtime_shift_* sections;
  results/p-rmw-20261006.tar.gz. Neither can be repaired by local exit changes.
- Next: genuine loop/opcode rejects; writable continuations require typed L1
  authority. U resolves native imports and runtime patch sections.
- Legacy exact IRQ rules await native privileged differential; codegen is not execution.
- Obsolete P variants retired; no large IR/images or removed generators in raw.
