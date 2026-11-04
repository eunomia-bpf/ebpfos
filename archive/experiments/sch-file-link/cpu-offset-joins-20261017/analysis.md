# Source CPU selections through offset PHIs

**Scheduler linked in place now:240/827 (+1).** The subsequent
[normal switch and forced-rollback checks](entry-analysis.md) link
`update_rq_clock`. Core93/331, fair27/87, rt5/42, deadline17/76;
[all23 file ratios](files.csv). Two complete programs newly admit:
`update_rq_clock` and `cpu_util`. Their [stable source/object/authority triples](provider-handoff.csv)
are retained for RT entry preparation. The paired admission check below was the earlier239-function checkpoint;
its two admissions alone claimed no entry switch. The follow-up records
one actual entry link. Individual execution counts and per-call costs remain unmeasured.

This work reads the retained compiled/unlinked `core.c` and `fair.c` units
directly, without waiting for another WK census. [Cause-first groups and owners](core-fair-classes.csv)
retain the larger native-prototype, entry-contract, trust and write-authority
groups with their owners. Among290 units with saved compilation, the source
matcher finds this remaining per-CPU form in exactly three roots/five
expressions. [Every scoped input/hash/cause](core-fair-census.csv),
[three actual source inputs](source-inputs.csv). The saved verdict cohort is
WK221501's812-function checkpoint; WK's later813 compiler-only result is not
invented into fresh verifier evidence. No whole-image batch is run.

The generic C++ matcher previously recognized only one i64 load from
`__per_cpu_offset`. LLVM can merge several such reads through PHIs or selects
before adding the template address. Their scalar deltas then survive instead
of reaching the existing typed CPU-instance producer, and the verifier refuses
the resulting pointer arithmetic. The repair accepts an acyclic, closed graph
of those same nonvolatile/nonatomic table loads. Every leaf keeps the existing
CPU-index width proof. The lowering still requires the actual native offset
table to be bound and read-only after initialization, and the actual template
to match its native storage. The read-only field-authority matcher shares
the recognition but creates no instructions.

When all leaf CPU values are identical, the original SSA value is reused.
Otherwise ordinary scalar PHIs/selects preserve the exact source predecessor
and condition. The existing producer selects the same original CPU allocation;
its nullable result and all field/type/lifetime/write checks remain. This does
not cast a scalar delta into a capability, clamp an index, copy per-CPU storage
or add a trust annotation. Foreign tables, volatile/atomic loads, arithmetic,
unknown/undef leaves and offset cycles still refuse. A64-node matcher-work
limit leaves larger graphs unchanged; it changes no kernel budget or source
loop. Ordinary LLVM dead-instruction removal cleans up unused old expressions;
observable numeric uses remain. Tracking handles keep the collected address
instructions valid during that cleanup.

One real4-CPU/4GiB KVM boot checks six complete before/after graphs, with six
actual load attempts and no log retries. `update_rq_clock` changes from the
unbounded pointer-arithmetic rejection at47 to complete admission, including
its real `sched_clock_cpu` provider. `cpu_util` changes from the same rejection
at45 to complete admission, including its generated read helpers.
`update_group_capacity` gains three source selections, but still rejects at
its earlier nonwritable `sched_group_capacity` destination,36→37. That is an
unchanged U/V obligation, not an advance. [Every actual verdict](functions.csv),
[loader receipts](loader-receipts.csv), [complete provider preparation](preparation.csv).
Zero missing real provider bodies; no placeholder or native scheduler body.
The three original WK verifier/libbpf logs and receipts are separately retained
under `results/sch-cpu-offset-joins-20261017-14/saved-WK/`.

Six positive index-join controls and six refusal cases pass, with768 bounded
host index comparisons. They check same/different CPU PHIs/selects, nested
and shared choices, volatility, atomicity, foreign storage, arithmetic,
undefined leaves and cycles. These scalar observers are compiler diagnostics,
not Linux execution. The existing nine-function storage suite also passes,
retaining wide-index, mutable-table, ordinary-pointer and native-layout
refusals, actual volatile field/template loads, nullable results and repeat
stability. [New controls](controls.csv), [storage controls](legacy-controls.csv).
The initial system pahole1.25 invocation refuses its unsupported option;
the final controls use retained1.31 plus its libraries from PP's published
tool archive. Both attempts remain raw.

Source-object BPF text shrinks79→69 slots for `update_rq_clock`,249→230 for
`cpu_util`,277→260 for `update_group_capacity`. [Static object sizes](code-size.csv)
include every body in those source objects; they are not JIT/native timing or
complete dynamic call-cost measurements. No new cost samples are collected.

The paired storage plugins are rebuilt from complete before/after source and
header trees. Other plugins/tools are frozen from SCH12, including its earlier
type plugin, rather than described as latest main's U regression work.
[Tool hashes](tools.csv). Actual load image: Linux7.1.8 build6, LLVM18.1.3/BPFv4,
vmlinux SHA256`77147199900a2fd1f139f490406ee554faa4e99f512a7d06b140c6dc843441bd`,
boot SHA256`aeda2428a840a13c3a661bbb34bcd439255c63a45771f7aba73cd34dd72f8ced`.
Approved typed-store/global-argument checks and all instruction/state budgets
remain. Its historical2048-subprogram ceiling differs from upstream256;
this image has no RT entry substrate and establishes no activation.

Raw commands, exact source/compiler/header inputs, original WK logs, paired
IR/ELF/authority, controls and actual KVM output are under
`results/sch-cpu-offset-joins-20261017-14/`. [Counts](counts.csv) and the
[checked input archive](archives.csv) retain the small extracts. The same
admission image is retained in `results/sch-callee-closure-20261016-08/image.zip`.
The subsequent entry preparation and execution inputs are retained separately;
[entry results](entry-analysis.md) track publication and owned scratch retirement.
No prior provider or borrowed build is removed.
