# Minimal BusyBox execution set

The kernel is the pinned `72237ebe70b95811fec4451d6a0c3fa141b6841c`
source, archived outside the shared checkout. `configs/busybox-minimal.config`
keeps networking and block disabled and enables ACPI so all four KVM vCPUs
come online. `trace.config` adds the upstream function tracer and kallsyms.

```sh
mkdir -p /tmp/busybox-kernel-src
git -C kernel archive 72237ebe70b95811fec4451d6a0c3fa141b6841c |
  tar -x -C /tmp/busybox-kernel-src
KERNEL_OUT=/tmp/busybox-trace-build \
  EXTRA_CONFIG="$PWD/experiments/m2-busybox-set/trace.config" \
  ./scripts/build-busybox-kernel.sh /tmp/busybox-kernel-src 4
./experiments/m2-busybox-set/run.sh \
  /tmp/busybox-trace-build/arch/x86/boot/bzImage \
  results/m2-busybox-set-20261001
python3 experiments/m2-busybox-set/analyze.py \
  --raw results/m2-busybox-set-20261001 \
  --vmlinux /tmp/busybox-trace-build/vmlinux \
  --baseline results/m2-whole-kernel-20261001/vmlinux/coverage.tsv \
  --trace-kernel-revision 72237ebe70b95811fec4451d6a0c3fa141b6841c \
  --report experiments/m2-busybox-set/joined.md
```

`run.sh` turns function tracing on immediately after `/init` mounts tracefs,
runs `busybox sh -c 'echo EBPFOS | cat; cat /hello'`, then turns it off. It
exports the trace as gzip/base64 over the serial console after tracing stops.
`analyze.py` decodes the trace, rejects missing workload markers or per-CPU
overruns, resolves each function address through the traced `vmlinux` DWARF,
and joins exact symbol names to the earlier vmlinux LTO census. The trace
window excludes kernel startup and the initial tracefs mounts. ftrace cannot
see inline, assembly or uninstrumented functions, so the count is a lower
bound. The earlier compiler/verifier outcomes are comparisons across kernel
configurations and revisions, not verdicts for this traced image.

Raw console, decoded trace, per-function join and image hash are under
`results/m2-busybox-set-20261001/`; the tracked aggregate is `joined.md`.

To rank x86 operations in the executed set, run
`sh experiments/m2-busybox-set/run-frontier.sh`. The script extends P's
measured form table with every exact form in the saved LTO inventory, invokes
the current KOperation generator, and traverses each traced function's
same-IR direct-call closure. `frontier.md` ranks forms by exact-joined
functions affected and by closures with only one distinct unmapped form.
Raw per-function, per-form, catalog and generated-table rows go under
`results/m2-busybox-frontier-20261001/`. This is preflight analysis;
compiler and verifier counts remain those in `joined.md`.
