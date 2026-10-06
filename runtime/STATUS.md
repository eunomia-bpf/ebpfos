# Lane R status

- Production: C++ LLVM/libbpf; Python orchestration/reports/tests only.
  No deleted generators, source/IR regex, kernel or verifier modifications.
- Latest measured control: 981 roots /105,863 source trace events,
  kernel9acfc86b3, Linux7.1.8, LLVM18.1.3, frozen C++859b5dff,
  context authority2588850f, native metadata498d8caf/U image badc3f17.
  Image SHA5eddfcaf493bb3f28857db619b6c917a7dd5fbf4ce995790c3d42ffe1fca3f16.
- Reused755 final objects byte-for-byte; fresh stock checked every one.
  No new compilation or Kbuild in this control; no duplicate native variant.
- Real KVM: admitted/reloaded/bound23/23/23; exercised/clean21/21.
  Compiled calls6,270; counted native fallbacksZERO; stdout identical.
  Divergence-1, both QEMU exits0, F_GUEST_END, no console recovery.
  Both guests held shared KVM lock, four CPUs/2GiB.
- Uncalled: is_mergeable_anon_vma, tracefs_d_revalidate; excluded from21.
  Background/control included; imports/export calls/trace share unmeasured.
  One workload equality result, not general semantic or rollback proof.
- First stages unchanged: load730/codegen143/entry69/running21/extract11/
  lower3/resolve2/workload2. No bind rejection or stock-verdict class change.
- Largest load classes: native permission246, terminal instruction117
  (incompletely classified), typed container116, scalar dereference73.
- Previous matching981 control -> current: built755->755/admitted23->23/
  composed21->21: all deltasZERO. Call-total variation is not a compiler gain.
- Fixed parent deadline including KVM-lock wait. Driver now owns the QEMU
  deadline after lock acquisition, with one timeout value for both phases.
  Twenty-one host diagnostics pass, including queued real-flock regression.
- --reuse-build takes a completed frozen batch into fresh admission/compose
  output without rebuilding. Partial/duplicate cohorts are rejected; earlier
  guest diagnostics retained. Live partial992 batch correctly refused.
- Raw results/r-guest-deadline-20261006.tar.gz. Prior source-context raw,
  objects/units compressed; restored guest/object outputs retired after run.
- Current published pin:992 roots /106,859 events, c850dcfc0.
  M2's matching full C++ round is active; no completed992 running count yet.
  Reuse its outputs for composition; do not duplicate kernel/compiler build.
- U's committed7a0caa6d fixes cloned lock prototypes; paired guest pending.
  Source-effect discovery restores two pairs; previous755 ELF had no wrapper
  relocations, so discovery alone had no measured admission/composed gain.
- Next: consume current matching992 batch and all admissions together;
  report first-stage clusters and end-to-end clean running count.
