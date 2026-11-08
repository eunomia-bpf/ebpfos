# BusyBox page-fault entry

This adds the original `fault_in_kernel_space` address classifier as a fifth
independently loaded component beside the existing thirteen Linux entries.
WK's completed open-boundary table admits its body and closure. Real page
faults from BusyBox enter both compiled versions. The selected source is
read from the retained execution image's original `arch/x86/mm/fault.o`;
the existing instruction lifter handles its boot-selected limit. No new
KOperation, native registration or verifier rule is added.

```sh
python3 archive/experiments/rt-component-runtime/native-entry/run.py --busybox-fault \
  --source-group results/rt-busybox-vma-20261014-04/source.bc.gz \
  --out results/NEW-RUN
python3 archive/experiments/rt-component-runtime/native-entry/extract_fault.py \
  --run results/NEW-RUN --out /tmp/NEW-TABLES
```

One object per version contains the original source as a direct subprogram
and its diagnostic entry. The compiled C manager uses the existing product
loader and tracing-set runtime for initial binding, eight switches and
removal. A child faults on CPU 1; an observer on CPU 2 releases it only after
the publisher on CPU 0 starts changing the actual binding. Each completed
call retains its original version. Every switch preserves the other four
registration journals, and removed code receives no later workload calls.

Separate native and compiled KVM guests run the same BusyBox file workload,
96 user faults at twelve boundary/vsyscall addresses, and 256 ordinary
mapped-page value checks. Native return observation reads the declared
Boolean byte and also saves the full register word; upper register bits are
not part of Linux's Boolean return value. Neither private source replay nor
a user-space classifier supplies these results.

The unchanged source owns no mutable kernel fields or registrations; its
write table is empty. The registration inverses here belong to the runtime's
actual entry bindings. This is compatible code replacement on one retained
L1 image, with diagnostic counters and holds. Complete source effect
discovery, joint all-user layout migration and physical code reclamation
remain open. [Measured results and limitations](fault-analysis.md).
