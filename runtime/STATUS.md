# Lane R status

- Unified code production uses C++ LLVM/libbpf tools only; Python orchestrates.
  No removed generator, kernel source rewrite or verifier change.
- Completed frozen 20261005-c58c6a6dc round: 1,016 canonical functions,
  113,133 trace events; LLVM 18.1.3 / C++ snapshot 6928c24a.
- Built 743; attempted all 743 in real four-vCPU / 3 GiB KVM:
  stock-admitted 10. Reloaded the exact ten objects on the same native
  binding image: loaded/bound/running/exercised 10/10/10/10.
- Compiled calls 977, native fallbacks zero; BusyBox stdout identical to
  native. Counters include control boundaries and background kernel calls.
  All bindings cleared and roots drained/resumed before output comparison.
- First end-to-end stages: running 10, verifier 371, resolve 276, open 85,
  codegen 151, entry 65, link 45, extract 11, lower two.
- Largest classes: missing extern variable BTF 268, denied native kfunc 181,
  missing object BTF 79, other/interleaved verifier 72, container offsets 57.
- Source pin /workspaces/canonical/20261005-c58c6a6dc/; executed image is the
  same kernel revision with LLVM native bindings and generic test owner:
  .build/r-c58-route/native/kernel-build/arch/x86/boot/bzImage.
- Runtime BTF, symbols and KOperation IDs come from that executed image;
  source ABI/cohort remain frozen. prepare_native_runtime.py invokes C++/C
  tools for this handoff. No source/IR text analysis or ELF modification.
- Fixed map-info output reuse (EFAULT), real loaded-program markers and
  per-root quiesce release. Third resumed composition attempt completed.
  Earlier native boot SIMD fault fixed by source target attributes (6928c24a).
- Raw results/r-unified-c58-20261005/: guest.log, stock-loads.tsv, composed/
  guest.log, composed-outcomes.tsv, report/summary.json, first-stage-counts.json.
- API, per-function counters and limitations: runtime/NATIVE-COHORT.md.
  Four guest-command tests and strict C driver build pass; native binding
  tests and actual fixed-image boot are recorded with this round.
- Movement: latest unified composed 0 -> 10; supporting built 779 -> 743,
  admitted seven -> ten. Changed cohort/image/compiler, not a paired gain.
  Historic redirection count 31 is a different route.
- Next: freeze M2's newest published pin, rerun all entries, and address the
  largest first-stage cluster through the C++ compiler/authority pipeline.
  Current objects/shared cut inputs and one native build variant retained;
  redundant source snapshot and finished large logs removed/compressed.
