# Lane R status

- L1 package admission, epoch publication/drain and rollback work.
  `make kvm-test` last passed 10/10 in four-vCPU KVM:
  `results/kvm-test-20261003T232442Z/`.
- Latest M2 pinned f696 cohort: **892/1,031 compiled / 221 actual admitted**,
  including 115 source-bearing and 106 probe-only. One empty loader success
  is excluded. Inputs: `/workspaces/canonical/20261004-f696333e3/selected892-audited/`.
  The DWARF source audit after specialization does not prove native arguments.
- BTF stubs cover **220/221** actual admitted names; `slab_alloc_node` lacks
  a BTF FUNC. There are **144** available real-argument route objects.
- `entry.py --section-plugin --section-features` selects boot-patched text
  before machine lowering; `--x86-plugin` then lowers its instructions.
  CPU features were captured in an actual four-vCPU route guest.
- P's MC lifter accepts volatile register MOV streams, with no memory or flag
  effects. Memory clobbers and other volatile streams retain their lowering.
- Normal-cut same-input controls fail the denied `cpu_feature` import.
  Retry admits `fault_in_kernel_space`; the pointer query still fails stock
  `scalar_or_null` arithmetic. No source body or verifier limit was changed.
- Fresh all-144 KVM diagnostic: **27 admitted / 117 rejected / 25 exercised /
  1,135 compiled calls**, no fallback/import calls, matching output. Exit 1
  because the selected package was incomplete.
- Final four-vCPU, 3-GiB KVM: **27 composed / 23 exercised / 700 compiled calls**,
  zero native fallback/import calls, identical BusyBox output, no trace drops
  or overruns, first divergence -1, guest exit 0. The new scalar provider
  made **228** calls. Raw: `results/r-section-entry-20261004/`;
  API/result/handoff: `runtime/composed-section-entry.md`.
- Reused route image differs from native census image; SHA-256
  `4deace9532802c24f6fc0db28c1673fee41321db42b2554cbe4e46254d6e2473`.
- This rule: **892 -> 892 compiled / 221 -> 221 admitted / 26 -> 27 composed**.
  M2's unrelated 891 -> 892 compilation is cited, not attributed to R.
- Volatile MOV host differential matches native; entry tests pass 25/25.
  No kernel rebuild/submodule change; generated IR stays in the reused build.
- Next: remaining real-argument bodies and LTO-promoted ABI recovery. Direct
  pointer writes need the design's field-ownership proof; staged outputs are
  transitional. S owns load/attach and direct entries; V owns type recovery.
  Arena isolation is not verification. The discarded read-only-callee retry
  and stopped raw-extraction oracle remain recorded in prior raw results.
