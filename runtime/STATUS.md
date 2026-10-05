# Lane R status

- Unified code production is C++ LLVM/libbpf only; Python orchestrates.
  No removed generators, kernel source rewrites or verifier changes.
- Latest completed round: frozen 20261005-5ed9fab6c, 993 canonical functions,
  106,551 source trace events; LLVM 18.1.3 / C++ snapshot 82dea67e.
- Built 730: codegen 141, entry 65, link 44, extract 11, lower two.
  All 730 attempted on the stock verifier in real four-vCPU / 3 GiB KVM.
- Admitted 12; exact-object reload loaded/bound/exercised all 12 together.
  Clean end-to-end running 11. Compiled calls 1,241; native fallbacks 17,
  all sigaction_compat_abi (two compiled calls). It is excluded from 11.
- BusyBox stdout identical to native; every binding cleared, drained and
  resumed. No rollback fault injection or general correctness proof.
  Counters include control/background calls; trace share/imports unknown.
- First end-to-end stages: running 11, verifier 409, resolve 308,
  codegen 141, entry 65, link 45, extract 11, lower two, workload one.
  Leading classes: missing variable BTF 297, denied native kfunc 216,
  other/interleaved verifier 85, typed-container offsets 46. Zero ELF opens fail.
- Actual executed image: .build/r-5ed-route/native/kernel-build/arch/x86/boot/
  bzImage, same 5ed kernel with LLVM native bindings and generic test owner.
  Runtime BTF/addresses/KOperation IDs come from that image; source ABI and
  cohort stay frozen. Canonical source image is a different executable.
- run_native_round.py now orchestrates ABI/native Kbuild/metadata/cut/BPF/
  stock admission/exact-object composition/report as one command.
  Reporter joins stock -> workload once, retaining native-fallback failures;
  absent trace/import counters stay unknown. 46 reporting tests pass.
- Raw results/r-unified-5ed-20261005.tar.gz: stock-loads.tsv, guest.log, composed/
  guest.log, load-summary.json, report/summary.json, first-stage-counts.json,
  round-summary.json. Report replay fixed a double workload join; no VM retry.
- Measurement movement vs c58: built 743 -> 730, admitted 10 -> 12,
  bound 10 -> 12, clean running 10 -> 11. Cohort/image/compiler changed;
  this is not a paired compiler gain. Historic redirection 31 is separate.
- Details and all per-function calls: runtime/NATIVE-COHORT.md.
- Report-only replay verified: same 730/12/11 and 1,241/17 counters; no new boot.
- Inventory-only preparation verified: --build-btf-tools retains the full cut
  with no authority filter. It makes no new admission/execution claim.
- Active: 1,020-function a306 pin, C++ 0a66e466; build native bindings then
  attempt every object and compose admissions. Current clean running: 11.
- One current native build retained; old native intermediates and redundant
  source snapshots removed. Shared cut inputs/ELFs retained; logs compressed.
