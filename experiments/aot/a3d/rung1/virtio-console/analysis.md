# Virtio console output in the boot comparison

## Question

Does the virtio console deliver the same bytes to the host in native and focused AOT boots, while BusyBox and block-device output still agree?

## Setup

The existing virtio workload checked that `/dev/hvc0` existed, then read and checked the virtio block oracle. Device presence alone did not exercise console output. Every declared rung workload now also writes `EBPFOS-VIRTIO-CONSOLE` to that console. The block hash and size checks remain part of the workload.

The regression test extends the existing `tools/aot/test_rung.py` module. It reuses the shared guest launcher, workload script and output comparison helper. For each arm it replaces the declared console's null backend with a QEMU file backend. It requires the host file to contain exactly the expected payload and compares every workload's stdout and stderr. No kernel code or measurement framework changes.

The guest uses the matching native32 Linux 7.1.8 capture and the separately frozen refreshed startup AOT control. That control contains the complete captured early PIC source class and earlier same-native32 dispatcher companions. It is a partial image control. The retained kernel source contains the previously recorded repairs and is not a clean pinned tree. Existing BusyBox/initramfs staging and read-only block inputs are reused. Exact images, workloads and QEMU settings are in `config.json`; actual host command receipts are retained with the raw run.

## Results

| Check | Result | Raw output |
| --- | --- | --- |
| Focused boot-helper unit | Pass; functional tests retain their clock contract | `results/rung1-minimal/virtio-console-focused-unit.log` |
| Native console write | Host receives the exact expected payload | `results/rung1-minimal/virtio-console-files-after-kvm/aot/native-hvc.bytes` |
| Focused AOT console write | Host receives the same exact payload | `results/rung1-minimal/virtio-console-files-after-kvm/aot/aot-hvc.bytes` |
| Remaining prepared native variants | Exact host console payload and configured workload streams pass | `results/rung1-minimal/console-native-ladder` |
| BusyBox and virtio block output | Stdout and stderr match native | `results/rung1-minimal/virtio-console-pytest-kvm.log` |

The initial direct run also passes, with its comparison extract in `results/rung1-minimal/virtio-console-data-kvm/comparison.csv`. The reusable pytest regression then passes with independently retained raw boots.

A configuration-input control exposed a test harness omission: the new test
initially staged only its workload script and omitted configured files and
setup commands. The actual native boot failed with
`cmp: /console-oracle: No such file or directory`; this was a harness failure,
not a kernel or compiler rejection. The test now forwards the configured
files, setup and kernel arguments to the existing guest launcher. The
committed oracle fixture is copied by the setup command and checked by a
workload in both boots. The corrected KVM test passes with the exact console
payload and matching workload streams. The initial missing-file failure
remains under `results/rung1-minimal/virtio-console-files-before-kvm`; the
corrected run is `virtio-console-files-after-kvm`.

The same regression also passes on every remaining prepared native variant.
Each run uses that variant's own saved native image in both arms and records
`native-reference-control` explicitly. The new console write, host payload
and all declared workload streams agree, including filesystem, namespace
and BPF workloads where configured. The BPF variant reuses the already
BPF-enabled isolation image; the current full project configuration keeps its
own narrower feature selection. These are new console-I/O input controls,
not later-rung AOT execution. Commands, configs, raw boots and successful
exit receipts are under `results/rung1-minimal/console-native-ladder/`.

## Limits

This tests console output with a fixed payload. Console input, flow control and concurrent ports are outside this control. The minimal native/focused-AOT pair and the remaining prepared native configurations execute the workload change. Later native controls use the same native image in both arms. It does not establish their complete configured source execution. MEASURE owns complete compilation, build-time verification and coverage reporting. Full rung 1 remains pending.

## Conclusion

The boot workload now exercises a real console write. Actual KVM output reaches the host unchanged in native and focused AOT boots, alongside matching BusyBox and block output. The existing rung test module retains this regression.
