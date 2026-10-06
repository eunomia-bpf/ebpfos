# P status (2026-10-06)

- Lane: C++ LLVM MC opcode lifting and resumable loop splitting.
- New: constraint-bound REP STOSB/W/L/Q + optional SHR64ri emit LLVM loops.
- Closed native SP read/unchanged-output/write identity removed; live SP and
  intervening allocations retain native operations. No kernel/verifier change.
- Native differential: 90,009 comparisons; nine unsupported forms, two open
  SP identities excluded; LLVM verification and seven BPF codegen fixtures pass.
- Live narrow AX -> wider STOS failed differential and is excluded. Constant
  i32 zero retains the observed LLVM18 native zero-register semantics.
- Matching 1,006-root cut cohort, pin6531 / R db39f5fc recipe:
  **790/22/21 -> 791/22/21** compiled / stock admitted / composed running.
- Bound together22; 4,410 compiled calls; zero fallback; BusyBox native equal.
- Both real KVM guests exit0, no console recovery, four-vCPU/2-GiB shared lock.
- New compilation dup_task_struct now fails native kmem_cache allocation
  permission. All22 admitted objects identical; no admitted/running gain.
- Five STOS sites across five units; four previously compiled roots preserved.
- Raw: results/p-string-stores-20261006.tar.gz; STRING-STORES.md.
- First-failure residue: CX14, live SP8, runtime_shift section4,
  invalid register/token28; bounds_or_loop12 unchanged.
- Writable tree continuations require persistent typed L1 authority; readonly
  snapshots cannot authorize writes. Before-loop bounds need their own proof.
- Legacy clear-page CALL alternatives await differential; exact rule remains.
- Earlier IRQ 27eb1eba: matching992 pair768/22/21 ->778/22/21;
  irq-regions.md, results/p-next-20261006.tar.gz.
- Earlier graph/PAUSE77dd9c18: matching981 pair755/23/20 ->755/24/22;
  attributable +1admission/+1running; results/p-loop-live-20261006.tar.gz.
- Assigned terminal109:39atomic/70store endpoints, zero missing-exit logs;
  dd57ab6c, TERMINAL-ENDPOINTS.md, results/p-terminal-20261006.tar.gz.
- Next: remaining opcode failures and genuine bounded-step admission;
  caller-held resource scopes and writable state need their L1 contracts.
- Own completed IR copies retired; raw compressed; no removed generators used.
- Snapshot repair: cold lifter/probe and all18 unified plugins/two metadata
  tools build; committed header hierarchy replaces fragile flattened lists.
- Fresh lifters pass90,009 native comparisons. Latest P measured791/22/21;
  no new cohort execution or gain claimed for this preparation-only repair.
- Raw results/p-frontier-20261006.tar.gz; SNAPSHOT-HEADERS.md. CX14 includes
  U exception conventions; sampled SP8 needs native scheduling-thunk ABI.
- M2 pre-STOS recipe8e9a rerun:790/22/21; no composed-running gain.
  Raw results/m2-unified-8e9a-20261006/report/summary.json.
