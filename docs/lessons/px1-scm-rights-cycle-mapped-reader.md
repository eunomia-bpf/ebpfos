# A mapping retains future methods after file descriptors disappear

The [mapped-reader prototype](../../experiments/proto/scm-rights-cycle-mapped-reader/README.md)
and [32-case CSV](../../experiments/proto/scm-rights-cycle-mapped-reader/measurements.csv)
ran in real KVM Linux. One native reader had a shared, read-only mapping
before all reader descriptors and external socket roots closed.

Collection released its unmapped peer within 1.409–12.734 ms of request
start, while the mapped reader remained present. All 16 untouched mappings
invoked their original ring/linear fault methods afterwards, under the
opposite task creation selector. The prefaulted controls needed no second
fault. All 1,024 updated payload bytes, original magic and view fields
matched. A 30.095–34.480 ms hold preserved them. Unmap closed the VMA before
clean final reader release; all 64 objects were freed.

The trap is looking only for descriptors and currently entered calls when
retiring file methods or data. A VMA holds a file reference and retains
future fault and close hooks. Its untouched page can require old code after
every descriptor and queued owner disappears. Keeping a prefaulted page
readable alone would not expose that future callback dependency.

The runtime's effect ownership must include these retained mapping hooks
and their data lifetimes. Removing queued references neither removes the
VMA nor rebinds its methods. Native `remove_vma` closes the mapping before
putting its file; the measured release snapshot sees no remaining VMA.
This extends [retained reader ownership](px1-scm-rights-cycle-retained-reader.md)
to a passive mapping owner with no ordinary read-body entry.

The mapping is read-only for the application but observes writes through
the companion kernel writer; mapping permissions do not imply immutable
bytes, consistent with [the alias control](read-only-alias-not-immutable.md).
No concurrent snapshot, migration or mapping replacement was tested.

This instrumented native diagnostic executes no eBPF or component replacement.
Control and writers also pin native code. VMA counters decrement before
callback return and do not prove general frame quiescence. Timing ranges
are bounded observations rather than guarantees.
[Analysis and retained raw path](../../experiments/proto/scm-rights-cycle-mapped-reader/analysis.md)
record all outliers and the pre-module watchdog diagnostic; no row repair
was needed.
