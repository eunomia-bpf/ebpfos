# Producer-layout word bounds: analysis and compiler handoff

Question: can an existing pointee description on a loaded/returned pointer
select a missing word bound when recursive source-address tracing fails?
The earlier source-layout selector did not change `select_task_rq_fair`.
This question adds a producer-description lookup after that selector.

Raw: `results/proto-sched-pointee-word-checks-20261016-01/`. Reconstruct the
same 778 compiled units from the frozen 827-original WK062409Z census,
compiler `fab7fa73a013e09e6e5a2b7946fb80e998873686`, LLVM18.1.3/BPFv4,
image `4523b5a21be188f8e51102bd6ed6881672ccde8c428040a72018b97042efd21a`,
BTF `30e391a06231dfe5bf6ee46aaaea9f0346027cc45f8e614d5f73120bdc3442bb`.
This is the retained image with the two approved generic pointer/argument
rules and historical 2048-function cap; submitted objects remain below the
upstream 256-function cap. No verifier, JIT, budget or product change.

The [C++ pass](check.cpp) reads only the existing two-integer
`ebpfos.btf.pointee` description on a memory address's producer. It resolves
the described object and constant offset to an exact complete eight-byte
scalar field, excluding pointers, unions, padding, larger/partial fields,
unknown or malformed descriptions, narrow indices and stack objects.
The description selects a check; it grants no property to the actual pointer.

At the actual load/store/atomic/lowered-memory instruction, check its
original 64-bit logical word index against zero. On success, clone the
original GEP with index zero and execute the original memory instruction.
Resume immediately after that instruction. There is no saved state, loop
cut, new pointer, extra memory read, type annotation or write declaration.
Preserve volatile properties, operation width, alignment, atomic order,
instruction operands and existing metadata. Twenty-one host controls cover
these cases, actual-use placement, address escapes and repeat identity.

Integer interfaces retain the preceding diagnostic −ERANGE policy; other
interfaces retain the existing terminal operation. New failure effects
invalidate caller optimization promises. This does not establish Linux
cleanup/error propagation or absence of failures on a real workload.
No original scheduler body is executed or switched in this admission study.

Eleven checks in six originals affect 36 linked roots. Twelve earlier
rule diagnostics remain in both forms; all real compiled callees are kept.
Twelve writer diagnostics derive zero new rows and identical loading tables are
used. [Exact producer sites](producers.csv) record the six mask/CPU-field
reads in `select_task_rq_fair` and five other source memory uses.

The paired KVM loads leave **290/827 known admitted bodies versus151 proof**,
zero gains and zero losses. Compilation stays778, with345 rejected,
143 not checked and49 uncompiled. Every before status reproduces. Each
form retains one identical preparation refusal (`sugov_init`'s scheduler
callee ABI mismatch), then completes35 fresh loads:70 total. Each has24
instruction-stat records, one complete program and maximum665/664 processed
instructions respectively, unchanged1,000,000 limit and no truncated log.
Maximum object function count49 is below both caps.
[Counts](counts.csv), [all827](functions.csv), [loads](loads.csv),
[verification limits](verification-scope.csv).

`select_task_rq_fair` passes its old variable offset into `cpumask`. It next
refuses `R4 is ptr_sched_domain invalid variable offset: off=168,
var_off=(0x0; 0x1ffffff8)`, the flexible mask tail. A complete fixed word
was not established there; do not infer its allocation extent from the
containing structure. The other first failures remain: container recovery
in `wake_bit_function`, unavailable `__schedule` import, map object passed
where a typed argument is required, and the callback argument interface.
`ttwu_queue_wakelist` still admits, including its complete test program.
[Changed originals](changed-bodies.csv), [named checks](named-checks.csv).

The selected root ELF sizes are523→523,81→82,204→205,1390→1380,114→115 and
96→97 slots (names in [code.csv](code.csv)). Replacing variable address work
can offset new branches. All4810 before/after root slots are extracted in
[instructions.csv](instructions.csv); size is not a latency measurement.
The current comparison is independent-body evidence, not an admitted
827-body object or a causal result for WK's newer compiler/image.

No new timing study repeats the already measured zero-word-check question.
The same actual task-mask fragment's prior paired window differences are
−0.303..+0.625ns with identical-code variation −0.303..+0.313ns. This is a
net fragment cost, not the price of the layout lookup (which runs only in
the compiler), an isolated branch, or any newly changed full scheduler body.
[Prior fragment measurement](../../../../../../experiments/proto/archive/performance/sched-record-word-cost/README.md).
The inherited check-cost table keeps NULL, array, CPU selection, budgets
and whole PELT measurements separate; no aggregate per-call price follows.

U gets the additional layout supplier and exact actual-use placement. V gets
remaining pointer-origin, lifetime and container obligations. P needs no new
checking rule. WK gets frozen named-body evidence and explicit not-checked/
not-compiled cells, with no real-entry or BusyBox credit. Canonical IR/BTF,
images and borrowed builds stay in place; no own `.build` tree is created.


The compiler/control artifacts are compressed losslessly after all readers
finish; a per-file size/hash comparison checks the archive before removing
the uncompressed duplicate. This preserves exact compiler inputs and all
failed load/ABI records until analysis and CSV publication. No setup failure
or partial named check receives admission credit.


After analysis and CSV push `95b214dfb`, the completed raw tree was retired
(3,637 files; 690,827,264 allocated bytes). Source and extracts remain.
[Removed path and reader checks](retirement.md).
