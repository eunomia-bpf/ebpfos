# Lane R status

- L1 admits packages, publishes epochs, drains calls, migrates state, and
  falls back to native on route failure. `make kvm-test` last passed 10/10 in
  four-vCPU KVM: `results/kvm-test-20261003T232442Z/`.
- Pinned f696 cohort: 1,031 BusyBox-executed functions. The newest published
  per-function cut selection compiled **890** and reports **222** stock-verifier
  admissions: `/workspaces/canonical/20261004-f696333e3/selected222/`.
- Generated BTF stubs represent 221/222 admitted signatures; 143 real-argument
  route objects exist. `slab_alloc_node` lacks a BTF FUNC in this image.
- Serial printk split one `COMPOSED_ENABLED` line in a prior guest: line-based
  selection found 24 although the guest substituted 25. The selector now
  recovers active providers from the final provider summaries, ignores
  interleaved suffixes outside the selected object names, and compares the
  recovered count with `COMPOSED_RESULT` before forming a package.
- A real four-vCPU, 3-GiB KVM run from the 890/222 selection loaded **25**
  providers, exercised **22**, made **692 compiled calls**, and had **zero
  native fallbacks** and **zero native-import calls**. Native and composed
  BusyBox output was identical, and the guest exited 0. Raw:
  `results/r-published222-route-20261004/final/`.
- This round: compiled **890 → 890**, admitted **221 → 222** (V's
  static-stack retry), composed **25 → 25**. The route change fixes
  incomplete package selection; it does not claim a new compiled function.
- Next: add a real-argument object and typed stub for an admitted source body
  when its stock-verifier proof is available. Existing direct writes to
  borrowed kernel pointers meet read-only rejections; staged writeback remains
  transitional until V proves direct typed access. Arena isolation is not
  verification. S owns load/attach failures and direct entries.
