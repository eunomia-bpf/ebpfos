# U status (2026-10-05)

- Provider-bound unified driver landed for the matching dd9ff image. C++
  resolver found 56 admitted-provider edges; two `can_vma_merge_*` roots now
  bind `is_mergeable_anon_vma` as compiled code. Full 1,009-root four-vCPU
  KVM: **761 compiled / 18→20 stock admitted / 16→17 clean running**;
  native-permission first failures 249→247, container offsets 124→124.
  Image SHA `5fada650ffdca2a0f11a007312e7f18c3365212126284178140e33560daca2c8`;
  raw `results/u-provider-full-dd9-20261005.tar.gz` and
  `PROVIDER-BOUND-DD9.md`. The newer 1,062-root set remains unmeasured here.
- C++ cut resolves direct/indirect native imports, source fallbacks and
  admitted compiled exports. C++ BTF authority emits the per-hook kfunc and
  M3 field tables consumed by the kernel's standard registration path.
- A matching-image LLVM body proof now allows typed mutable inputs and void
  results for native bodies with no calls, stores, atomics or volatile loads.
  On the c775 broad cut, 27→162 names registered; lock/get-put and pointer
  lifetime imports remain denied. See `READONLY-NATIVE-AUTHORITY.md`.
- Four-vCPU broad c775 KVM: **747 compiled / 18 stock admitted / 16 clean
  running**, 332 first native permission, 52 typed offsets, five distinct
  kfunc-limit failures. R's older c775 image gave 747/19/16, 322/49/five;
  global-BTF and compiler changes confound that count comparison. Raw:
  `results/u-readonly-broad-c775-20261005.tar.gz`.
- Four-vCPU authority-filtered c775 KVM: **145 compiled / 22 admitted / 18
  running**, first native permission zero, typed offset 22. Prior filtered
  final-three image: 145/22/19 with the same admitted set. Raw:
  `results/u-readonly-c775-20261005.tar.gz`.
- The new broad image moved `pid_child_should_wake` past permission into a
  trusted-pointer rejection and `bad_inode_permission` into a libbpf BTF
  prototype mismatch; no new admission. Five distinct-kfunc-limit roots
  have no admitted-provider edge in the recorded direct-call targets.
- TSC effect c775e673d: paired four-vCPU load ordinary denied both,
  component denied→admitted. Raw: `results/u-tsc-20261005.tar.gz`.
- Pushed kernel `76bbaaea4`: Clang preserves the existing context
  acquire/release annotations as BTF FUNC tags. Pinned pahole 1.31 and
  libbpf read all three tested effect tags; raw host evidence is
  `results/u-effect-tags-20261005.tar.gz`. No KVM admission claim yet;
  the latest 1,062-root result stays 791/21/18 (change 0/0/0).
- Next: generate paired typed wrappers from BTF effect tags in C++, register
  them in the image, then run the matching set and count permission/offset
  failures. Keep stock verifier limits unchanged.
