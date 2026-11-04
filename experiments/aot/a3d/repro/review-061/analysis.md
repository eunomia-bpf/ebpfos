# REVIEW-061: use the existing bpftool build target for feature capture

The approved row in `/workspaces/.agent-state/ebpfos-lanes/OM1/review/candidates.csv`
identifies a duplicate bpftool/libbpf build recipe in
`tools/componentizer/sections/capture-features.sh`. The script now calls the
existing root target:

```sh
make -C "$repo" bpftool BPFTOOL_OUT="$run/bpftool"
```

This replaces only the local `mkdir` and direct kernel-tools `make` call. The
existing `$run/bpftool/bpftool`, `$run/bpftool/libbpf/include/bpf` and
`$run/bpftool/libbpf/libbpf.a` consumers are unchanged. The shared Makefile owns
the output-directory creation, underlying kernel recipe and ordinary job setting.
No second build implementation, new flag or wrapper is added.

## Actual command and result

The modified production entrypoint was run from `/workspaces/repository` on
shared `main`:

```sh
python3 tools/compiler.py sections capture-features \
  /workspaces/repro-inputs/native.bzImage \
  /workspaces/repro-inputs/native.vmlinux \
  /workspaces/repro-inputs/review-061-features
```

The own output directory was fresh. The complete command builds through the
root `bpftool` target, dumps this image's BTF, compiles the real BPF collector
using the generated headers, links its userspace helper against the generated
libbpf archive, builds its initramfs and boots the matching retained Native image
in KVM. Available memory was26GiB before this run. No full rung was restarted.

The shared target produced all three expected paths. The KVM command completed,
its helper reported `FEATURE_CAPTURE_RC 0`, and the ordinary production validator
accepted all24 unique feature words and wrote768 feature/bug bits. This checks
both the shared target's output paths and all existing consumers through a real
guest result, rather than stopping at a successful make invocation.

The native image pair is the retained Nov3 cohort under the existing REPRO input
directory. This test does not claim the later incomplete rebuild produced a new
Native image, nor does it establish full Source completion or rung A/B verdicts.
The image and original full-run inputs/results were unchanged. The feature
capture output remains available under the dedicated own input directory.

Raw evidence is under `results/repro-rung1/review-061`: the complete build/capture
log, guest serial log, QEMU status, feature table and output-path observation.
The script itself removed its ordinary regenerated rootfs, initramfs and dumped
header after successful capture. The bpftool build output and captured feature
bits remain for review/reuse.
