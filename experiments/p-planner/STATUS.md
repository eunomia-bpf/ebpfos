# P status (2026-10-06)

- Lane: C++ LLVM MC opcode lifting and resumable loop splitting.
- New: user-read CALL target copied while its MCContext is alive.
- Original reproducer:ASan heap-use-after-free in MCExpr::getKind; fixed exits0.
- Committed regression:28 ASan cases (8 accepted/20 unsupported),400,000 native
  comparisons across8/16/32/64-bit reads; preflight/LLVM/BPF codegen pass.
- Section/data forms remain U's; no verifier/kernel/ELF change.
- Whole-source LLVM inventory:1006 roots scanned,zero missing;5 sites in
  __x64_sys_rt_sigreturn,copy_fpstate_to_sigframe,fpu__restore_sig.
- Recorded blockers:entry BTF,stack limit,CX; no admission gain established.
- Latest completed R unified measurement:824/25/23 compiled/admitted/running,
  1006/6531,625204a4/db39.25 bound,7090 calls,zero fallback,BusyBox equal.
- No new cohort KVM or count gain claimed for this correctness repair.
- Raw results/p-loop-frontier-20261006.tar.gz; PARSER-LIFETIME.md.
- R terminal audit:zero missing-EXIT messages; store/atomic log endpoints
  do not prove malformed terminal instructions. No synthetic returns added.
- R bounds/loop13:3 explicit infinite tree loops;10 pointer-bound diagnoses.
- Tree steps need retained writable pointer authority through L1 re-entry;
  readonly saved-pointer casts cannot authorize writes. This admission is blocked.
- Printed residue:CLI24sites/23roots,STI22/15,STAC1/1,LFENCE1/1,FNINIT1/1;
  diagnostic counts overlap/are incomplete. Q owns caller-held IRQ scopes.
- Prior CALL461f4965:preserve original MC-decoded wrapper target/effect/frame;
  native20000 comparisons,13 unsupported; closed SP identity only.
- Matching P1006/6531 frozen control:791/22/21 ->798/22/21 (+7/0/0).
- Six CALL roots newly compiled but original preempt_schedule_thunk lacks BTF;
  alloc_pid reader also clears then allocation permission denial.
- All22 admitted objects identical;22 bound/21 exercised;5165 calls;
  zero fallback,BusyBox equal,both KVMs exit0.139 roots rebuilt/867 unchanged.
- Raw results/p-stack-calls-20261006.tar.gz; STACK-CALLS.md.
- Prior STOS c6a431dc:790/22/21 ->791/22/21,90009 native comparisons;
  results/p-string-stores-20261006.tar.gz. Different recipe from latest R.
- Terminal dd57ab6c:109 endpoints=39atomic/70store,zero missing exits;
  TERMINAL-ENDPOINTS.md,results/p-terminal-20261006.tar.gz.
- Snapshot e4ce6417:committed header hierarchy/cold builds;
  SNAPSHOT-HEADERS.md,results/p-frontier-20261006.tar.gz.
- Next:real loop-state authority and remaining opcode admission; consume the
  R/M2 matching e8e cohort result when complete. No removed generators used.
- Own obsolete builds/large IR retired; completed raw compressed.
