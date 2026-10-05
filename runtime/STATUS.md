# Lane R status

- Unified production is C++ LLVM/libbpf; Python orchestrates and reports.
  No removed generators, source/IR regex, kernel rewrites or verifier changes.
- Latest completed: frozen a306 pin, 1,020 functions / 108,363 trace events,
  LLVM 18.1.3 / C++ 0a66e466; native build includes global-variable BTF.
- Built 758: codegen 179, entry 70, extract 11, lower two; compiler link zero.
  All 758 attempted on stock verifier in real four-vCPU / 3 GiB KVM.
- Admitted 17; exact-object reload loads and binds all 17 together.
  Exercised 15, clean end-to-end running 14. Compiled calls 989, fallbacks 17.
  All fallbacks: sigaction_compat_abi (two compiled calls), excluded from 14.
  kernfs_active and tracefs_d_revalidate are bound but uncalled, also excluded.
- BusyBox stdout identical to native, first divergence -1, guest exit zero;
  every binding clears/drains/resumes. No general correctness/fault proof.
  Counters include control/background calls; trace share/native imports unknown.
- First stages: running 14, verifier 658, resolve 82, codegen 179, entry 70,
  link one (libbpf relocation), extract 11, lower two, workload three.
  Leading classes: native kfunc permission 332, other/interleaved verifier 174,
  missing variable BTF 53, typed-container offsets 49; no ELF-open failures.
- Actual image: .build/r-a306-route/native/kernel-build/arch/x86/boot/bzImage;
  matching BTF/addresses/KOperation IDs from that image, source ABI frozen.
  SHA-256 and all per-function counters: runtime/NATIVE-COHORT.md.
- Raw results/r-unified-a306-20261005/: build.tsv, stock-loads.tsv, guest.log,
  guest-wire.log, composed/guest.log, round-summary.json, report/summary.json,
  report/end-to-end.tsv and report/first-stage-counts.json.
- First host decode failed after completed stock guest: RCU printk interrupted
  two base64 frames. Recovery retains warnings, validates gzip CRCs; all 758
  verdicts replayed without reboot. Original failure logs remain. 49 tests pass.
- --build-btf-tools inventories without authority re-cut; --replay-guest and
  --report-only reuse completed evidence. Positive calls required for running.
  Zero of 82 removed generators present, none restored or called.
- Vs 5ed: built 730 -> 758, admitted/bound 12 -> 17, exercised 12 -> 15,
  clean running 11 -> 14. Changed cohort/image/compiler; not a paired gain.
- Next: newest M2 pin + committed definition typing and generated native-import
  authority; largest cluster is denied native kfuncs. Keep sigaction fallbacks
  explicit while S investigates. Shared cut inputs/ELFs retained; own completed
  native source snapshot removed and large finished logs compressed.
