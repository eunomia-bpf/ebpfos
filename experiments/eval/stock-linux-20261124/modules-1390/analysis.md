# Stock prebuilt module payload and shared measurement route (RQ6)

Job1390/trial1795533790624048213 returns0. The170,322,112B official
Ubuntu mainline modules package is decoded in memory; only overlay is
retained. Its package member is108,074B compressed and the decoded ELF is
519,169B, vermagic7.1.8-070108-generic SMP preempt mod_unload modversions.
modinfo records no module dependencies. The actual module bytes and full
modinfo/decode receipt are retained here and in the one tree's
inputs/stock-modules. No boot binary, source tree, module compilation,
image build or guest is created: CC/LD/AR0/0/0. The raw binary_retained:false
field refers to the boot-image slot, not this explicitly retained module.

The previous stock command was a co-run preparation. The requested real-
application table uses the existing isolated service and compilation
measurements instead: each gets a single-image mode for the ten stock-slot
repetitions. Applications report absolute arm values, no invented paired
ratio; normal Native/AOT paired behavior stays the default. Compilation
loads the prebuilt overlay before the unchanged data-disk setup and timed
libbpf command. No second workload implementation is introduced.

1391 is a failed test invocation (wrong module owning Measurement), before
any assertions. Correct1392 passes the existing focused test, including
single-arm absolute reporting and the default paired ratio. No new pytest
node, full test suite, compiler/verifier/JIT change or performance result.
Actual stock boot/uname, module load and applications remain unexecuted.

The original c642 Native base is archived outside will at
um760:/srv/archive/ebpfos-images/phobos-vt/04-isolation/inputs/native.bzImage,
as recorded by the09:22 restore marker. Single-slot stock installation and
that exact archive restoration must occur between cohorts; never keep a
second base on will. The bounded direct SSH test currently returns255/TCP22
timeout. The maintainer's working restore transport is requested in the
handoff, with no maintainer approval question. All current image consumers
must finish before a base replacement or quiet timing starts.
