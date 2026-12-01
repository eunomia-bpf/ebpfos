# Compiler objects and guest runtime objects have different sizes

Case3 job2650 merged two new roots into the retained loop control using
image.prepare defaults. Its compiler entries named unstripped objects,
whereas the actual control used pack_runtime's stripping/coalescing/gzip
and Native-BTF provider metadata. The new guest payload contained2.54GB
of objects instead of44.13MB of stored runtime objects. Every exported
4GiB guest then recorded OOM:workloads lost image-link before timing;
process arms repeatedly lost stress-ng-vm. Lower latency with that missing
interference is not evidence of an implementation benefit.

Reusing the existing runtime packing step restores the intended input
representation; enlarging guest memory or reducing the workload would
change the experiment. The component preparer's --package-only reuses the
already bound objects, so this repair does not require another compiler or
image build. Original failed-group data stays in
[cohort-2650](../../../experiments/perf/realtime/scoped-sleeper-20261129/cohort-2650/summary.json).
The corrected package's stored/decoded sizes,operation descriptors and
unchanged object code are useful preparation observations before its
existing host dry run; no new gate or fixed classifier is introduced.
