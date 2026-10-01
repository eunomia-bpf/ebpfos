# U status

- P x86-IR switch: `p-inventory.py` inventories the 37 round-8 codegen
  objects against the running vmlinux BTF. Raw
  `results/u-imports-p-20261001/`: 431 unresolved occurrences, 259 names;
  204 distinct pointer-prototype candidates, 14 scalar candidates,
  8 aggregate/variadic args, 9 aggregate returns, 19 missing FUNC BTF,
  5 without global symbols. Candidate status is not an admitted binding.
- P's round-9 KVM retry with U's fget/fput binder still has 33 missing
  external BTF loader stops and zero verifier entries. Remaining work:
  guard-token lowering with pointer provenance and IRQ state, effect-safe
  registration, entry packaging, and KVM admission retry.
- Generator: four unchanged Linux translation units emit BPF ELF, including
  dummy via M2's generic six-argument packing pass. Run
  `experiments/u-imports/run.sh`; latest raw inventory:
  `results/u-imports-final-20261001/` (172 import occurrences, 123 names).
- Baseline before concurrent arch-port changes: 149 occurrences, 117 names
  (`results/u-imports-repro-20261001/`). Two of those 117 are now bound.
- Clang 19 x86 AST extraction found four acquire, three release annotations
  and cleanup classes for `fput` and `kfree`. All 127 filtered native-source
  parses completed without errors; raw `results/u-imports-final-20261001/`.
- Linked-vmlinux direct call graph: 92/123 imports reach a sleep root;
  22 encounter unknown edges; 18 have no observed sleep path. These are
  observations, not a proof of non-sleepability. Registered wrappers use
  conservative `KF_SLEEPABLE`.
- Automatically bound: `fget`/`fput` (2/117 baseline names), from
  `DEFINE_FREE(fput)` plus get/put naming and matching BTF types. Generated
  kernel wrappers (`b61e18ebf`, filter fix `77f43346b`) use KF_ACQUIRE,
  KF_RELEASE and KF_RET_NULL. LLVM import lowering preserves their BTF names.
- Four-vCPU KVM verifier: balanced reference probe loads; leaked reference
  fails `Unreleased reference id=2`. Raw
  `results/u-imports-ref-filter-kvm-20261001/guest.log`. Probe not attached.
- Four-unit admission retry: `results/u-imports-admission-20261001/guest.log`.
  Eventfd reaches `.spinlock.text`, pipe `mutex_lock`, brd `xas_load`;
  dummy source provider fails on net effect BTF, full unit lacks an entry.
  None of the four components loaded or executed.
- Remaining blockers: annotated locks need guard-token transformation and
  native pointer provenance. The arch mutex is an 8-byte handle, while the
  native BTF mutex is 24 bytes; direct pointer relabeling would be unsound.
  Three pairs are identified in `lock-pairs.tsv`; IRQ-save needs flag state.
  Other imports need ownership/effect contracts.
  Arena compat provides isolation, not verification.
