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
- Next: provide typed cross-function boundaries and generic L1 imports, then
  rerun the same paired matrix to test closure-size effects. The current
  import barrier prevents that causal conclusion.
