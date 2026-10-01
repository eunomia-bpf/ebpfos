# F status

- Works: LLVM mode pass and paired arch-port builds for 64 materialized
  functions across eventfd (14), pipe (42), and brd (8); real four-vCPU KVM
  load on Linux 7.1.8+ with raw verifier logs.
- Evidence: `results/f-current-kernel-20261001/guest.log`,
  `per-function.tsv`, `aggregate.json`; upstream repeat at
  `results/f-final-20261001/`.
- Outcome: 4/64 verified in each mode, 5/64 verifier rejected in each mode,
  55/64 blocked before verification. All five rejections are pointer/argument
  type failures. Twenty-seven closures grew; none reached verification.
- Scoped L1 repeat: `results/f-l1-scoped-20261001/` remains 4/64 verified;
  scoped iterator and file-flag imports lower, but earlier imports block load.
- Generic barrier effect: kernel `30939ab4c`, arch mapping; four poll probes
  in `results/f-barrier-smoke-20261001/` reach stock verifier and reject
  indirect `callx` (`unknown opcode 8d`, 0 processed).
- Next: rerun full matrix with barrier image; carry owned arena pointers and
  foreign handles across calls only after a typed contract exists. Native
  locks and object allocation still lack equivalent L1 imports.
