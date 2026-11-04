# Native continuation and re-entry overhead controls

Recorded from `results/proto-native-record-loop-reentry-20261010/`. Clang 18 native code runs in canonical Linux 7.1.8 #10 KVM, with hardware CPU-cycle counting restricted to userspace and guest CPU 0 pinned. A full record loop is compared with explicit continuation calls using several quanta and input counts beyond the earlier BPF fixture's admitted domain. This is a native C fixture/C++ measurement harness; no BPF object is loaded.

The [attempt extract](proto-native-record-loop-reentry-20261010.attempts.csv) preserves the initial `/init` error -13 before userspace, then the completed measurement using the same benchmark bytes. The archived original runner copies BusyBox/benchmark without restoring executable bits; the retry restores their execute modes. The [executable-mode lesson](../../lessons/cached-output-lost-executable-mode.md) records that preparation failure separately from the successful boot.

The [execution scope](proto-native-record-loop-reentry-20261010.execution.csv) preserves native/oracle and continuation-boundary checks. The [workload overview](proto-native-record-loop-reentry-20261010.overview.csv) and [timings](proto-native-record-loop-reentry-20261010.timings.csv) retain measured differences across quanta, inputs and trials. Native output/boundary agreement and user-only cycle measurements establish the selected continuation controls, with full distributions retained rather than a universal overhead estimate.

Current assessment: native re-entry evidence only. It supplies no compiled eBPF continuation runtime, BPF verification, kernel-context timing, whole-image gain or general performance bound. The failed first boot contributes no benchmark observations.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
