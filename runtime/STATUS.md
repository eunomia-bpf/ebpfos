# Lane R status

- L1 admits packages, publishes epochs, drains calls, migrates state, and
  falls back to native on route failure. `make kvm-test` last passed 10/10 in
  four-vCPU KVM: `results/kvm-test-20261003T232442Z/`.
- Pinned f696 cohort: 1,031 BusyBox-executed functions. The newest published
  per-function cut selection compiled **891** and reports **222** stock-verifier
  admissions: `/workspaces/canonical/20261004-f696333e3/selected891/`.
- Generated BTF stubs represent 221/222 admitted signatures; 143 real-argument
  route objects exist. `slab_alloc_node` lacks a BTF FUNC in this image.
- Serial printk split one `COMPOSED_ENABLED` line in a prior guest: line-based
  selection found 24 although the guest substituted 25. The selector now
  recovers active providers from the final provider summaries, ignores
  interleaved suffixes outside the selected object names, and compares the
  recovered count with `COMPOSED_RESULT` before forming a package.
- A real four-vCPU, 3-GiB KVM run from the 891/222 selection loaded **25**
  providers, exercised **23**, made **3,737 compiled calls**, and had **zero
  native fallbacks** and **zero native-import calls**. Native and composed
  BusyBox output was identical, and the guest exited 0. Raw:
  `results/r-selected891-route-20261004/final/`.
- The pinned cut-object audit classifies **35** selected admissions as
  map-only syscall probes, **one** without a syscall entry, and **186** as
  unclassified. A probe-only cut admission is not source-body verification;
  a separate real-argument route may still verify and run that function.
  Raw: `results/r-selected891-probe-audit-20261004/pinned-objects.tsv`.
- This round: compiled **890 → 891** (M2's `cputime_adjust`), admitted
  **222 → 222**, composed **25 → 25**. The admitted membership did not change.
- Exploratory host entry diagnostic (not execution): raw LLVM extraction of
  `vruntime_eligible` stopped at BPF `__multi3`, `special_mapping_close`/
  `do_output_char` at indirect `callx`, and `calc_global_load_tick` at x86
  `lock addq` inline assembly. This bypassed the normal ABI/import/machine
  passes, so the failures are not a route verdict. The same exploratory
  oracle hit three distinct blockers; stopped per lane rule.
- Next: add a real-argument object and typed stub for an admitted source body
  when its stock-verifier proof is available. Existing direct writes to
  borrowed kernel pointers meet read-only rejections; staged writeback remains
  transitional until V proves direct typed access. Arena isolation is not
  verification. S owns load/attach failures and direct entries.
