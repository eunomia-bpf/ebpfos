# Lane R status

- C++ LLVM/libbpf produces code; Python orchestration/reports/tests only.
  No deleted generators, source/IR regex, kernel/verifier changes or budgets.
- Current matching pin:992 roots /106,859 events, kernelc850dcfc0,
  Linux7.1.8, LLVM18.1.3; frozen C++4b8b168e, native metadata498d8caf.
  Native variant /workspaces/canonical/20261006-c850dcfc0/unified-4b8b168e/.
  Image SHA45921f40df156573e8299f4c3b81ba141231c668b97e2c9bfb32758405a2e13d.
- Reused M2's completed matching build; no duplicate Kbuild/BPF compilation.
  Every768 emitted object freshly stock-load attempted; admitted22.
  All22 reloaded/published/bound together; exercised/clean20/20.
  Compiled calls1,871; counted native fallbacksZERO; BusyBox stdout identical.
  Divergence-1; both QEMU exits0, F_GUEST_END, console recovery empty.
  Real four-vCPU/2GiB guests under shared KVM lock; build locks retained.
- Uncalled: kernfs_active, tracefs_d_revalidate; excluded from20.
  Calls include background/control; imports/private exports/share unmeasured.
  Workload equality is not a general semantic or rollback proof.
- Paired M2 source round:768 built/22 admitted+bound/21 clean/4,973 calls.
  Our unchanged recipe/image: compiled+0/admitted+0/bound+0/clean-1.
  kernfs_active has zero calls here; no causal compiler regression claimed.
- Prior R9ac control755/23/21 -> current768/22/20: +13/-1/-1,
  different cohort/image/recipe, not a paired compiler-effect comparison.
- First stages:load746/codegen145/entry65/extract11/lower3/running20/workload2.
  No link/open/resolve/bind rejection in this matching batch.
- Largest classes: native permission256, typed container118, terminal
  instruction118 (incompletely classified), scalar dereference74.
- --reuse-build uses the frozen recipe and compiler entry reports;
  refuses partial/duplicate cohorts. Fresh guests retain earlier raw logs.
  Source lane retired its variant after both R guests completed; new scratch
  now lives beside the variant, protected from its cleanup (host regression).
  Twenty-one host diagnostics plus all768-object KVM replay verify resume.
- Raw results/r-unified-c850-reuse-20261006.tar.gz; all per-root outcomes,
  counters, paired comparison and guest evidence. Large IR/images outside
  results; source M2 raw archived separately, no deleted generator restored.
- Previous21-count9ac control and resume host diagnostics archived.
- Snapshot fix: all18 C++ passes at522f2d52 build with S's route_debug.h;
  runtime image/ELF/map retained under build lock against producer reuse.
  Twenty-two host diagnostics pass; main metric gain0 (latest R20).
  Raw results/r-compiler-null-snapshot-20261006.tar.gz.
- Next: new6531 pin/final-form rebuild; M2 trace/reload currently in progress.
