# M3 C++ component toolchain port (2026-10-05)

- c2f61029/bf36c005 port complete: M3 invokes C++ replacements for retired
  Python product generators. Prior route/slice work is closed history.
- C++ joins whole-IR E2/P LLVM-pass facts; libbpf traverses BTF directly.
  No source/IR text parsing or regular expressions on the product path.
- The initial C++ port reproduced the complete canonical manifest. The latest
  rerun corrects erased BTF TYPE_TAG names in scalar/anonymous pointer contracts:
  142 named type versions, 1,005 component records and 84 owned versions refresh.
- Components: 1,605 (1,113 single-source, 482 shared/unresolved, 10 table-only).
  Median/max members 2/769. Assigned tables 1,001 (999 typed); unassigned 1,619.
  Typed/unresolved imports 17,083/213. BusyBox 584/1,031 assigned, 256 multi,
  447 unassigned. All manifest counts unchanged by the port.
- C++ field publication for U refreshes 1,088 version-bound rows: 9,708 total,
  6,444 candidates, 2,390 ambiguous, 874 no-writer. Ambiguity: 1,862 writer
  sources, 291 source types, four overlaps, 233 unresolved fields. No ambiguous owner.
- Real Clang IR/BTF tests pass registration, versions, offset bounds and
  ambiguity; user→rcu tag changes now differ and reject implicit migration.
- LLVM migration pass emits native code as IR; headers contain layout data.
  Native tests cover relocated copies, zero additions, overlap/length checks,
  schema rejection and version binding. Python renders reports/runs tests only.
- Four-vCPU KVM: sixteen live pipe buffers migrate 40→48 bytes at G quiesce;
  epochs 1/2/3 publish/rollback. Normal rollback and fault after eight entries
  each restore 14 native bytes; workload and guest statuses zero.
- Latest raw: `results/m3-field-version-20261005/`: C++ field consumer checks
  ownership versions with shared BTF model; stale versions now emit no declarations.
  Same unified-unit inputs retain 395 field rows / 160 programs byte for byte.
  Latest census: `results/m3-pointer-alias-20261005/`, all manifest deltas zero.
  Latest KVM: `results/m3-tag-contract-20261005/kvm/`.
  Earlier port: `results/m3-cpp-port-20261005/`. Reused builds in `.build/`.
  Reproduction and complete comparison: README.md and CPP-PORT.md.
- Arena diagnostics provide isolation, not verification. Original pipe
  methods remain native; aliases, lifetime and synchronization remain unproved.
- C++ stdout query replaces LK diagnostics' removed discovery metadata import;
  initial comparison matched 11,752 symbols. Field report uses C++ summary only.
  Raw integration: `results/m3-cpp-consumers-20261005/`; all census deltas zero.
- U/LK consumers use the shared C++ BTF model and refreshed generated data;
  rebuild cached declarations against these versions. Counts and owners stay
  unchanged. No unified end-to-end running gain is measured: zero new functions.
