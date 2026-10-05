# Lane R status

- L1 package admission, atomic epochs/drain and rollback work. `make kvm-test`
  last passed 10/10 in four-vCPU KVM: `results/kvm-test-20261003T232442Z/`.
- Latest pinned f696 cut: **892/1,031 compiled / 221 actual admitted**,
  including 115 source-bearing and 106 probe-only. Empty loader success
  excluded. `/workspaces/canonical/20261004-f696333e3/selected892-audited/`.
  Source presence after specialization does not prove native arguments.
- BTF stubs represent **220/221** names; `slab_alloc_node` lacks a BTF FUNC.
  There are **144** available real-argument route objects.
- `entry.py --address-plugin` uses LLVM use analysis for address-only pointers.
  The entry carries their original frame bits, including null, without a
  memory accessor. Dereferences, pointer escape and reconstitution reject
  classification. Other live pointers retain typed access and native fallback.
- Same normal-cut control rejects `copy_from_kernel_nofault_allowed` at
  scalar_or_null arithmetic. Candidate passes; no source body was rewritten.
- All-144 four-vCPU diagnostic: **28 admitted / 116 rejected / 26 exercised /
  1,183 compiled calls**, zero fallback/import calls, matching output.
  Exit 1 from incomplete admission; writes still need field authority.
- Final four-vCPU, 3-GiB KVM: **28 composed / 25 exercised / 739 compiled calls**,
  zero native fallback/import calls, identical BusyBox output, no trace drops
  or overruns, first divergence -1, guest exit 0. New query: eight calls.
  Raw: `results/r-address-entry-20261005/{control,all-available,final}/`;
  per-provider counts: `final/calls.tsv`. API/handoff:
  `runtime/composed-address-entry.md`.
- Reused route image differs from native census image; SHA-256
  `4deace9532802c24f6fc0db28c1673fee41321db42b2554cbe4e46254d6e2473`.
- This change: **892 -> 892 compiled / 221 -> 221 admitted / 27 -> 28 composed**.
  Existing census cited, not a simultaneous 892-object reload.
- Native address-frame differential passes 2,084 cases; entry tests 25/25.
  No kernel rebuild/submodule change; discarded compiler-gap IR was deleted.
- U `63f6f534` emits field candidates, without per-component authority at
  load time (`experiments/u-imports/FIELD-DECLARATIONS.md`). Staged outputs
  remain transitional until that binding lands; new query has no writes.
- Next: direct owned-field stores when U's load-time rights land, with
  rollback/output equality. Remaining route cuts need whole-LTO callback
  metadata before splitting; source ABI promotion also remains a gap.
  S owns load/attach/direct entries; V types. Arena isolation is not verification.
