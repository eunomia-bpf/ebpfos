# Virtio console output in the boot comparison

## Question

Does the virtio console deliver the same bytes to the host in native and focused AOT boots, while BusyBox and block-device output still agree?

## Setup

The existing virtio workload checked that `/dev/hvc0` existed, then read and checked the virtio block oracle. Device presence alone did not exercise console output. Every declared rung workload now also writes `EBPFOS-VIRTIO-CONSOLE` to that console. The block hash and size checks remain part of the workload.

The regression test extends the existing `tools/aot/test_rung.py` module and calls the production workload runner in `tools/eval/whole_image/image_workloads.py`. The runner captures every declared null character backend into a separate host file for each arm and cycle. It compares those binary streams alongside workload stdout and stderr. The regression also requires the console file to contain the exact expected payload. No kernel code or coverage calculation changes.

The guest uses the matching native32 Linux 7.1.8 capture and the separately frozen refreshed startup AOT control. That control contains the complete captured early PIC source class and earlier same-native32 dispatcher companions. It is a partial image control. The retained kernel source contains the previously recorded repairs and is not a clean pinned tree. Existing BusyBox/initramfs staging and read-only block inputs are reused. Exact images, workloads and QEMU settings are in `config.json`; actual host command receipts are retained with the raw run.

## Results

| Check | Result | Raw output |
| --- | --- | --- |
| Focused boot-helper unit | Pass; functional tests retain their clock contract | `results/rung1-minimal/virtio-console-focused-unit.log` |
| Native console write | Host receives the exact expected payload | `results/rung1-minimal/virtio-console-files-after-kvm/aot/native-hvc.bytes` |
| Focused AOT console write | Host receives the same exact payload | `results/rung1-minimal/virtio-console-files-after-kvm/aot/aot-hvc.bytes` |
| Remaining prepared native variants | Exact host console payload and configured workload streams pass | `results/rung1-minimal/console-native-ladder` |
| BusyBox and virtio block output | Stdout and stderr match native | `results/rung1-minimal/virtio-console-pytest-kvm.log` |
| Production comparison before capture | Unit reproduces a missed console mismatch while workload streams agree | `results/rung1-minimal/shared-console-before-unit.log` |
| Shared comparison after capture | Binary streams compare by port and cycle; corrupted stream fails | `results/rung1-minimal/shared-console-unit.log` |
| Production native/focused-AOT KVM comparison | Exact console bytes and all workload streams pass in the shared runner | `results/rung1-minimal/shared-console-kvm/aot/comparison.csv` |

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

The initial regression had its own guest loop, so normal ladder runs still
sent console bytes to QEMU's null backend. A focused unit reproduced the
result: different console bytes were accepted when workload stdout and
stderr matched. Capture and comparison now live in the production runner,
which automatically handles every declared null character backend. Binary
bytes, including embedded NUL and non-text values, compare separately for
each port and cycle. The existing CSV records these as `chardev:<id>` rows;
the timing rows still describe only workloads. The focused KVM test now calls
that same runner instead of keeping another boot/comparison loop. Its actual
native and focused AOT boots pass the console, BusyBox, block and configured
file/setup comparisons. Older raw runs remain unchanged.

## Limits

This tests console output with a fixed payload. Console input, flow control and concurrent ports are outside this control. The minimal native/focused-AOT pair and the remaining prepared native configurations execute the workload change. Later native controls use the same native image in both arms. It does not establish their complete configured source execution. MEASURE owns complete compilation, build-time verification and coverage reporting. Full rung 1 remains pending.

## Conclusion

The boot workload now exercises a real console write. Actual KVM output reaches the host unchanged in native and focused AOT boots, alongside matching BusyBox and block output. The shared production runner now retains and compares those bytes for normal rung boots; the existing rung test exercises that same path.
