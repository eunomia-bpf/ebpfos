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
- Full post-barrier raw: `results/f-l1-barrier-full-20261001/guest.log`,
  `per-function.tsv`, `aggregate.json` (Linux 7.1.8+, four vCPUs).
  Each mode: 4/64 verified, 7/64 verifier rejected, 53/64 libbpf open errors.
  Per-function verifier reasons: 5 pointer/argument, 2 indirect `callx`.
- Typed boundary probe: `results/f-typed-ctx-field-20261001/guest.log`;
  existing `arg:ctx` survives a real context field read, and AS1 arguments
  receive `arg:arena` BTF tags. The arena fixture only passes null.
- Paired typed rerun: `results/f-typed-full-20261001/guest.log`,
  `per-function.tsv`, `aggregate.json` (four-vCPU KVM): unchanged 4/64
  verified, 7/64 verifier rejected, 53/64 libbpf open errors per mode.
  First import failures: mutex lock/unlock 12, spinlock section 7, folio put 4.
- Typed poll callback route: `results/f-poll-smoke2-20261001/guest.log`;
  two indirect `callx` sites become L1 poll effect calls (one eventfd, two
  pipe queue registrations). Both reach verifier and reject on the synthetic
  null native file pointer after 4/5 processed instructions. Live queue/wake
  semantics require the owned-state cut and were not executed.
- Full route matrix: `results/f-poll-matrix-20261001/` (four-vCPU KVM):
  both modes 4/64 verified, 7/64 rejected (all pointer/argument), 53/64 open.
- Blocked: source still passes native owned/foreign pointers; no complete
  arena-root, handle, lock/IRQ, page-lifetime contract to carry their types
  soundly across units. Adding `__arg_arena` to AS0 native pointers would
  misstate their provenance. Next: rerun after Z/M1 land the needed boundary
  lowering; source-derived arena/handle pointers can then cross typed units.
