# AUDIT-005: reuse workstream outputs and supplied configurations

## Question

Can the existing build entry points honor a workstream's retained inputs without resetting the configuration or writing bpftool into the shared kernel source tree?

## Setup

Updated the existing Makefile and the existing full/BusyBox kernel scripts. `make LANE=<workstream>` now uses `/workspaces/<workstream>-inputs/build`, with IMAGE as the default producer. Explicit `BUILD_ROOT`, `KERNEL_OUT`, `KERNEL_IMAGE`, `LIBBPF_OUT` and `BPFTOOL_OUT` values remain usable; environment overrides are honored. Both kernel targets use the same workstream kernel output. bpftool uses its existing out-of-tree OUTPUT support, with its libraries under that output.

A fresh kernel output still initializes the same base and default fragments. A supplied `.config` is retained. Explicit `EXTRA_CONFIG` fragments still merge through Linux's own script. Kbuild's olddefconfig and incremental image targets still run; no private build pipeline, lock or admission policy is added. BusyBox's fresh-config fragment diagnostic is limited to initialization, because an arbitrary supplied configuration need not equal that recipe.

Host tests use real GNU make and the actual `kernel/scripts/kconfig/merge_config.sh` against synthetic Kbuild targets. They check output routing for different workstreams, supplied path overrides, one-time base initialization, preservation of an unrelated config value, and application of a later explicit fragment.

A four-CPU, 2048-MiB KVM guest boots the retained Linux 7.1.8 image at `/workspaces/IMAGE-inputs/01-minimal-dynamic-matched/native.bzImage`. It executes both changed scripts with GNU make, GNU readlink and dash, using the same actual Linux merge script and synthetic Kbuild targets. Raw output is under `results/audit-005/kvm-gnu-shell/`.

## Results

| Control | Result |
|---|---|
| Host path/configuration controls | 3 passed |
| Changed full and BusyBox scripts in real KVM | 1 test passed; fresh initialization, repeated reuse and extra fragments behaved as intended |
| Initial KVM dependency setup | Failed because BusyBox readlink lacks `-m`; failed attempts retained |

Merely staging GNU readlink and prepending its directory was insufficient under the BusyBox shell. Supplying dash and a consistent `/bin/sh` allowed the kernel merge script to use the intended GNU tool. These fixture corrections do not change the production scripts.

## Limits

No new kernel was built, linked or booted. The fixture's output files are not usable kernel images. The KVM result establishes execution of the changed shell/configuration procedure, not the correctness of a new kernel or a performance improvement. The host and guest use actual Linux config merging, but synthetic Kbuild targets do not establish Kconfig dependency resolution.

Existing configuration content is now authoritative when an output is supplied. Callers explicitly choose a fresh output/configuration when they want a new base. Consumers can pass an existing producer image directly through `KERNEL_IMAGE`; this patch does not rebuild or relocate the active IMAGE inputs. No full make test or coverage command was run.

## Conclusion

AUDIT-005's existing entry points honor workstream-owned/supplied output paths and retain a supplied configuration across builds. Focused host controls and real KVM shell controls pass, with their scope and earlier fixture failures retained.
