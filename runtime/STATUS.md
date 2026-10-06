# Lane R status

- C++ LLVM/libbpf produces code; Python orchestration/reports/tests only.
  No deleted generators, source/IR regex, kernel/verifier changes or budgets.
- Latest complete R round: matching c850992 roots /106,859 events,
  kernelc850dcfc0/Linux7.1.8/LLVM18.1.3; frozen C++4b8b168e.
  Native /workspaces/canonical/20261006-c850dcfc0/unified-4b8b168e/.
  Image SHA45921f40df156573e8299f4c3b81ba141231c668b97e2c9bfb32758405a2e13d.
- Reused all768 emitted objects; every one freshly stock-load attempted.
  Admitted/reloaded/published/bound22; exercised/clean21/21.
  Compiled calls4,996; counted native fallbacksZERO; BusyBox stdout identical.
  Divergence-1; both QEMU exits0, F_GUEST_END, console recovery empty.
  Real four-vCPU/2GiB guests under shared KVM lock; build locks retained.
- tracefs_d_revalidate uncalled, excluded from21.
  Calls include background/control; imports/private exports/share unmeasured.
  Workload equality is not a general semantic or rollback proof.
- Paired prior R768/22/20 ->768/22/21: compiled0/admitted0/bound0/clean+1.
  kernfs_active called again; unchanged bodies/verdicts; compiler credit0.
  Paired M2 source768/22/21 ->same counts; no admission gain claimed.
- First stages:load746/codegen145/entry65/extract11/lower3/running21/workload1.
  No link/open/resolve/bind rejection in this matching batch.
  Largest classes: native permission256, typed container118, terminal
  instruction118 (incomplete diagnostic), scalar dereference74.
- Runtime image/ELF/map retained under build lock against producer reuse.
  Owned source fixture replaced after snapshot; complete KVM control passes.
  Initial S route_debug.h snapshot omission fixed; all18 C++ passes build.
  Twenty-two host diagnostics pass; snapshot integration compiler credit0.
- Raw results/r-runtime-image-snapshot-20261006.tar.gz; per-root counts
  in NATIVE-COHORT.md;810 payloads checked, expanded evidence/scratch retired.
  Prior results/r-unified-c850-reuse-20261006.tar.gz retained.
  Host results/r-compiler-null-snapshot-20261006.tar.gz retained.
- Retired owned obsolete R260 build and R9ac cut-IR archive (~2GiB);
  keep shared SDK/native inputs, compressed objects; disk back under80%.
- New published pin /workspaces/canonical/20261006-6531fb1b5/:
  1,006 roots /106,793 events; all18 C++db39f5fc passes/tools now built.
  U/V koperation_result.h frozen in both compiler include layouts.
  Initial missing-header diagnostics retained; new-pin count unmeasured.
- R owns next full1006 round: .build/r-current-round + frozen SDK
  .build/r-current-compiler; native variant/extraction need one producer.
  Stock-load every final object, compose all admissions, report full stages.
