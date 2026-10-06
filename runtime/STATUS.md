# Lane R status

- Production: C++ LLVM/libbpf; Python orchestration/reports/tests only.
  No deleted generators, source/IR regex, kernel or verifier modifications.
- Completed pin: 981 roots / 105,863 source trace events; kernel 9acfc86b3,
  Linux 7.1.8, LLVM 18.1.3, backends/cut 859b5dff, authority 2588850f.
  Native metadata 498d8caf; read-only U native snapshot (recipe badc3f17).
  Image SHA 5eddfcaf493bb3f28857db619b6c917a7dd5fbf4ce995790c3d42ffe1fca3f16.
- No duplicate Kbuild. One active R variant; normal Kbuild and whole-IR
  work use the shared build lock; guests use KVM lock, four CPUs / 2 GiB.
- C++ discovered zero context pairs from executable BTF, two from source
  effects with matching executable prototypes; four image wrapper records.
  Final 755 objects contain ZERO wrapper relocations: no measured gain.
- Two container interruptions at extraction; partial build stopped upon
  discovering lost tags, with no load/guest. Partial is not a baseline.
- Reused completed cut; C++ hints select 63 current-source edges.
  All 755 final emitted objects stock-loaded, not synthetic test entries.
- Real KVM: admitted/reloaded/bound 23/23/23; exercised/clean 21/21.
  Compiled calls 5,323; counted native fallbacks ZERO; stdout identical.
  Divergence -1, QEMU/composed exits zero, F_GUEST_END present,
  console recovery empty. Both completed guests ran once.
- Uncalled: is_mergeable_anon_vma, tracefs_d_revalidate; excluded from 21.
  Background/control included; imports/export calls/trace share unmeasured.
  One workload equality result, not general or rollback proof.
- First stages: load 730, codegen 143, entry 69, running 21, extract 11,
  lower three, resolve two, workload two. No bind rejection.
- Largest load class: native permission 246; raw_spin_lock 25, slab alloc
  10, irqsave eight. Typed bounds 116, scalar 73; 117 terminal instruction
  diagnostics remain incompletely classified; raw failures retained.
- Previous R -> current: built 764 -> 755 (-9), admitted 23 -> 23 (0),
  composed 21 -> 21 (0). Different cohort/image/recipe: not paired.
  choose_new_asid newly admitted: 66 calls; ksoftirqd absent from cohort.
- --reuse-extraction refreshes C++ context metadata on the same frozen
  source/image, then rebuilds and freshly admits/composes every final form.
  Native resume keeps both context includes. Eighteen host diagnostics pass.
- Raw results/r-unified-9ac-source-context-20261006.tar.gz; partial archived
  separately. Objects/units compressed with payload verification; thin
  verdicts/recipes/counters in .build/r-9ac-route/round-metadata/.
- Next: extend generic C++ lock-region lowering for the 25 remaining
  raw-spinlock permission roots, then rerun all final forms on newest pin.
