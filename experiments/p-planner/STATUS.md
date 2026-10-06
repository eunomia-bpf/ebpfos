# P status (2026-10-06)

- Lane: C++ LLVM MC opcode lifting and resumable loop splitting.
- New: constraint-bound CALL64pcrel32 with MC-decoded native wrapper ABI.
- Symbolically check PUSH/MOV/CALL/POP/RET, all GPR restoration and stack balance.
- Preserve original wrapper target and exactly one effect, including observed
  return site/frame. Only closed read-SP/CALL/write-SP identity is removed.
- Live numeric SP, incompatible ABI, mutable targets and unknown effects stay.
- Native differential:20,000 comparisons;13 unsupported wrappers retained;
  module relocations, linked ELF, cut metadata and BPF codegen pass.
- Current product integration passes; return-only regressions retained;
  I runtime constants524,288 native comparisons pass with empty module assembly.
- Matching1,006-root cut cohort, pin6531 / native db39f5fc recipe:
  **791/22/21 -> 798/22/21** compiled / stock admitted / composed running.
- Six SP CALL roots newly compile; all six lack native BTF for the preserved
  preempt_schedule_thunk. alloc_pid reader failure also clears, then allocation
  permission denied. No newly admitted/running root, no compilation regression.
- All22 admitted objects identical; bound22, exercised21,5,165 compiled calls,
  zero fallback, BusyBox native equal. Both KVM guests exit0; no console recovery.
- Four-vCPU/2-GiB guests hold shared lock.139 affected roots recompiled,
 867 unchanged objects reused from frozen control; no deleted generators used.
- Raw results/p-stack-calls-20261006.tar.gz; STACK-CALLS.md.
- CALL13 sites/8 units; sched_balance_softirq now reaches caller-held CLI/STI.
- Residue: invalid register/token29, CX-output14, SP-output1 (Q), bounds/loop12.
- Assigned terminal109:39atomic/70store endpoints, zero missing-exit logs;
  dd57ab6c, TERMINAL-ENDPOINTS.md, results/p-terminal-20261006.tar.gz.
- Current log75store/44atomic endpoints; no fake returns or verifier changes.
- Next: real admission for preserved assembly calls and genuine loop steps;
  persistent writable typed state and caller-held scopes need L1 contracts.
- Prior STOS c6a431dc:790/22/21 ->791/22/21,90,009 native comparisons;
  STRING-STORES.md, results/p-string-stores-20261006.tar.gz.
- Earlier IRQ27eb1eba:768/22/21 ->778/22/21, results/p-next-20261006.tar.gz.
- Earlier graph77dd9c18 attributable+1admitted/+1running;
  results/p-loop-live-20261006.tar.gz. These use different matching cohorts.
- Snapshot e4ce6417: hierarchy preserves relative headers, cold unified builds;
  SNAPSHOT-HEADERS.md, results/p-frontier-20261006.tar.gz.
- Own obsolete builds/IR retired; raw compressed; one active build variant.
