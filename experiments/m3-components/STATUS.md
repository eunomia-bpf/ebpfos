# M3 C++ component toolchain port (2026-10-05)

- c2f61029/bf36c005 port complete: retired Python product generators are
  not restored or invoked. Prior route/slice work is closed history.
- C++ joins whole-IR E2/P LLVM-pass facts; libbpf traverses BTF directly.
  No source/IR text parsing or regular expressions on the product path.
- Fresh E2/P passes on pinned canonical linked IR reproduce the complete
  manifest JSON payload byte for byte. All 3,520 layout records across 3,357
  named BTF types match, including typedefs, bitfields and callable interfaces.
- Components: 1,605 (1,113 single-source, 482 shared/unresolved, 10 table-only).
  Median/max members 2/769. Assigned tables 1,001 (999 typed); unassigned 1,619.
  Typed/unresolved imports 17,083/213. BusyBox 584/1,031 assigned, 256 multi,
  447 unassigned. All manifest counts unchanged by the port.
- C++ field publication for U is byte-identical: 9,708 rows, 6,444 candidates,
  2,390 ambiguous, 874 no-writer. Ambiguity: 1,862 writer sources, 291 source
  types, four overlaps, 233 unresolved fields. Ambiguous rows select no owner.
- Real Clang IR/BTF tests pass typed registration, member/version sets,
  unsigned offset bounds, callable types, aliases and ownership ambiguity.
- LLVM migration pass emits native code as IR; headers contain layout data.
  Native tests cover relocated copies, zero additions, overlap/length checks,
  schema rejection and version binding. Python renders reports/runs tests only.
- Four-vCPU KVM: sixteen live pipe buffers migrate 40→48 bytes at G quiesce;
  epochs 1/2/3 publish/rollback. Normal rollback and fault after eight entries
  each restore 14 native bytes; workload and guest statuses zero.
- Raw: `results/m3-cpp-port-20261005/` and
  `results/m3-cpp-migration-20261005/kvm/`. Reused builds in `.build/`.
  Reproduction and complete comparison: README.md and CPP-PORT.md.
- Arena diagnostics provide isolation, not verification. Original pipe
  methods remain native; aliases, lifetime and synchronization remain unproved.
- C++ stdout query replaces LK diagnostics' removed discovery metadata import;
  all 11,752 interface symbols match. Field report now uses C++ summary only.
  Raw integration: `results/m3-cpp-consumers-20261005/`; all census deltas zero.
- Next: U/LK consume the version-bound manifest and field table. No unified
  end-to-end running gain is measured; this port adds zero composed functions.
