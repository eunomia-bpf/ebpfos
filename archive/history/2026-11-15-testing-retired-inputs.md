# Retired-input test recipes from docs/testing.md (moved 2026-11-15)

These recipes read the retired /workspaces/*-inputs folders. Moved by the coordinator (operator, 2026-11-15: "旧的会误导的不要关闭, 要拆掉丢掉"). Kept as written.

```sh
PYTEST_ADDOPTS='-m function_check' \
EBPFOS_LIVEAOT_INPUTS=/workspaces/LIVEAOT-inputs \
EBPFOS_PTVIEW_INPUTS=/workspaces/ptview-inputs \
EBPFOS_PTVIEW_IMAGE=/workspaces/ptview-inputs/bzImage \
make kvm-test PYTHON=/workspaces/.agent-state/full-test/venv/bin/python \
  KERNEL_IMAGE=/workspaces/VERIFIER-inputs/build/arch/x86/boot/bzImage \
  GUEST_CONFIG=/workspaces/TEST-inputs/guest-cases.json
```


The retained live controls use different image pairs. For `aot-entry`, set
`EBPFOS_LIVEAOT_CONFIG=/workspaces/TEST-inputs/live-entry-control.json`. For
`runtime-view` and `aot-view`, set
`EBPFOS_LIVEAOT_CONFIG=/workspaces/TEST-inputs/live-scoped-control.json`.
Both use `EBPFOS_LIVEAOT_INPUTS=/workspaces/LIVEAOT-inputs`. The scoped pair
has cgroups enabled; the entry-only Native2/AOT5 pair fails before
publication because `/sys/fs/cgroup` is unavailable. The scoped pair's
kernels are from 30 Oct 2026, before kernel `5e741d1bb` (31 Oct) made
`link_create.target_fd` the cgroup scope and before `66de86a57` (3 Nov)
removed `BPF_KERNEL_RULE_SCOPED_FUNCTIONS`; the current loader therefore
reaches publication and gets `-EINVAL`, with linked entries 0. Both views pass
(linked 2, restored 2) only when the loader sends the retired flag bit and a
zero `target_fd`. A Nov-4 pair (`plt-inputs/timing/current`) at or after
`66de86a57` reaches publication with the committed loader and `--cgroup`, so
the rule-link ABI belongs to the committed client; that pair still fails the
replacement assertion because its native image leaves `hex_to_bin` trusted and
the entry bytes never change. The Oct-30 pair's own loader publishes, but
writes an unparseable transaction receipt. These existing checks exercise
continuing selected workers, an unselected peer, matching workloads and
rollback. Full-producer acceptance remains a separate function result.


The AOT container case uses its own image profile. Run it through the same
marker and Make target with the matched component-AOT image:
The reader override below is rebuilt for the current target-qualified
source-record format and this retained image's original public kernel-rule
header. Mixing the newer writer with the older retained reader makes its
receipt invalid JSON; a current-UAPI build on this older kernel fails
publication. The [matched KVM report](../experiments/testclean/analysis.md#matched-source-record-readers-on-the-retained-scoped-image-november-4)
retains both failures, the compatible build and its passing rerun.

```sh
PYTEST_ADDOPTS='-m function_check -k test_per_scope_versions_on_aot_image' \
EBPFOS_AOTDEMO_INPUTS=/workspaces/AOTDEMO-inputs \
EBPFOS_AOTDEMO_BTF=/workspaces/AOTDEMO-inputs/component-aot-fixed.vmlinux \
EBPFOS_AOTDEMO_LINKER=/workspaces/TEST-inputs/build/source-record-reader/image-link-kernel-matched \
make kvm-test PYTHON=/workspaces/.agent-state/full-test/venv/bin/python \
  KERNEL_IMAGE=/workspaces/AOTDEMO-inputs/component-aot-fixed.bzImage
```

