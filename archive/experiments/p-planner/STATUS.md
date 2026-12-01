# P status (2026-10-06)

- Workstream: C++ LLVM MC opcode lifting and resumable loop splitting.
- New: locally balanced IRQ regions with multiple restore guards and work
  conditional on saved IF. Preserve CFG/effects; consume stock IRQ token once.
- MC PUSHF64/POP64r,CLI,STI; bound flags read where IF is observable.
  No flags-slot read, assumed IF, synthetic return or verifier/kernel change.
- IRQ regression:800,000 host IF-model comparisons;12 unsupported cases.
- Matching1,020/e8e/5d control825/24/23 ->826/24/22 compiled/admitted/running:
  +1/0/-1 observed. All24 admitted object bytes identical to control.
- call_rcu newly built, fails load:KOperation33211(PUSHF64) not registered.
  sched_balance_rq additional region lifted; dynamic-stack failure persists.
- Two roots rebuilt/control failures reproduced;1,018 unchanged outcomes
  reused. All826 stock-loaded;24 reloaded/published/bound together.
- Both locked four-vCPU/2GiB KVMs exit0/F_GUEST_END,recovery[];
  7,550 compiled calls,zero fallback,BusyBox equal,divergence-1.
- IRQ-CFG.md:unexercised kernfs_active/tracefs_d_revalidate;no code gain.
- Raw results/p-irq-cfg-20261006.tar.gz includes exact826 ELFs.
- Printed residue:CLI28sites/24roots,STI25/17,STAC1/1,LFENCE1/1,FNINIT1/1;
  diagnostics overlap/are incomplete. Q owns caller-held IRQ scopes.
  Tree steps need retained writable pointer authority through L1 re-entry;
  readonly saved-pointer casts cannot authorize writes. This remains blocked.
- Prior861dd7c3:copy MC symbols before context teardown;ASan28 cases,
  400,000 native user-read comparisons. PARSER-LIFETIME.md;
  results/p-loop-frontier-20261006.tar.gz. No measured count gain established.
- PriorCALL461f4965:preserve MC-decoded wrapper target/effect/frame;
  native20,000 cases. P1006/6531 frozen791/22/21 ->798/22/21 (+7/0/0).
  STACK-CALLS.md;results/p-stack-calls-20261006.tar.gz.
- PriorSTOSc6a431dc:790/22/21 ->791/22/21;90,009 native comparisons;
  results/p-string-stores-20261006.tar.gz. Different recipe from current.
- Terminaldd57ab6c:109 endpoints=39atomic/70store,zero missing exits;
  TERMINAL-ENDPOINTS.md,results/p-terminal-20261006.tar.gz.
- Kernel010ea1942 pushed:readonly PUSHF64 descriptor/proof in component hook.
- Paired KVM registration fixtures:three marked shapes reject->admit;
  four restricted shapes still reject;syscall admit unchanged. JIT checked.
- BusyBox delta unmeasured:historical rerun queued40+min,then retired
  for R/M2 current round. No partial build counted;no metric gain claimed.
- PUSHF-COMPONENT.md;results/p-pushf-component-20261006.tar.gz.
- Latest separate5bc8 completed839/26/23;new1,012/2d pin round pending.
- Next:R/M2 matching image with010ea1942;retained loop-state authority.
