# Workstream R status
- Unified C++ LLVM/libbpf produces code;Python orchestration/reports/tests.
  No deleted generators,source/IR regex,ELF repair or verifier changes.
- Completed new-pin round:1,020 roots/108,149 events,e8e943776,
  stock Linux7.1.8/LLVM18.1.3;C++5bc8fbae/native metadata5d58047e.
- 839 built;all839 freshly stock-loaded;26 admitted/reloaded/published/bound.
  23 exercised/clean running;5,296 compiled root calls;ZERO native fallbacks;
  BusyBox stdout identical,divergence-1. Both locked four-vCPU/2GiB guests
  exit0,F_GUEST_END,recovery[];zero accepted reload/publication/bind failure.
- Same-image M2 control825/24/23 ->839/26/23:
  compiled+14/admitted+2/bound+2/measured running+0. No build/admission lost.
  New admissions can_vma_merge_left/right execute30/18 calls.
  All14 newly emitted objects still reject;no isolated lowering-pass credit.
- Uncalled:is_mergeable_anon_vma,kernfs_active,tracefs_d_revalidate.
  First two had5/32 calls in M2 control;variation offsets two running gains.
  C++ and provider coverage(no seed->25) changed together;fresh bodies only.
- Prior R824/25/23 on1,006/6531 ->839/26/23 on1,020/e8e:
  compiled+15/admitted+1/running+0;new hrtimer_active executes10 calls.
  Cohorts share982/add38/remove24;no isolated pass or runtime attribution.
- First stages:load813/codegen101/entry66/extract11/lower3/running23/workload3.
  Native permission293 remains largest precise cluster;scalar97,
  store-end93/atomic-end57/container44;log endings are incomplete causes.
  Zero ELF-open/BTF-resolution barrier. Stock verifier/budgets unchanged.
- Reused M2 immutable unified-5d58047e variant,not a new kernel build:
  /workspaces/canonical/20261006-e8e943776/unified-5d58047e/,
  SHA d7f5ac6dc266dac18220aa35b6faeb1b498530d456d9532e4c146adb699d2da9.
- Code:locked native snapshot now accepts flat published image.bzImage
  as well as Kbuild layout;three snapshot checks+ten existing host checks pass.
- Private exports/native imports/workload call share remain unmeasured;
  root counters include background/control. Bounded equality is not a proof
  of general semantic equivalence or rollback. Arena compat isolates only.
- Raw results/r-e8e-5bc8-20261006.tar.gz;all26 counters in NATIVE-COHORT.md.
  Small metadata .build/r-e8e-5bc8-metadata;frozen SDK .build/r-e8e-compiler.
  One reused R build;exact839 ELF/cut archive readback outside raw results.
  Obsolete2.09GB cut retired;exact824 prior ELF control retained.
- Active next round:C++5c416be5,same e8e/M2 image,warm seed26.
  SDK .build/r-latest-compiler;raw results/r-e8e-5c416-20261006/.
  Native identity query now prepared once per snapshot;13 host checks pass.
- End composed count26 bound /23 clean exercised-running on1,020/e8e.
