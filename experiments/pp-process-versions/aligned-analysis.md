# A process-specific split policy that uses its argument, 2026-10-16

Two BusyBox-launched process groups now select among three versions of one
memory-policy routine: the original Linux constant-denial
`special_mapping_split`, an intentional allow-all variant, and a new variant
that permits only 64-KiB-aligned split boundaries. The new verified body
uses the actual address argument. It needs no helper, map, execution context
or change to the existing pure-function binding contract.

Separate native/compiled four-CPU, 2-GB KVM guests each pass five update
phases with different versions in the two groups at every phase:

| Observation in the new stage | Per guest |
|---|---:|
| Versions / source program loads per version | 3 / 1 |
| Updates / same-view no-ops | 8 / 2 |
| Existing VMA bindings replaced | 48 |
| Actual Linux policy checks, including calls after table handles close | 24 |
| Shared-file alias bytes checked across phases | 20,971,520 |
| Final backing-file bytes checked | 2,097,152 |
| Earlier object/file/rebind policy checks | 1,130 |
| Errors | 0 |

The new policy accepts aligned and rejects unaligned requests in both
processes, including after rollback and reuse. Requests span 64 KiB so both
of Linux's split boundaries satisfy the same alignment condition. Disjoint
fresh interior ranges ensure earlier successful splits cannot bypass the
policy checks. The VMA count returned by each rebind matches the exact
growth from successful splits. Both groups observe the same RAMFS backing
pages, verify every byte after each phase and retain the original Linux
fault handlers. Earlier COW/fork isolation and failed-update checks pass.

The same live RT manager handles 21 requests: eleven views publish, ten
refuse. Its entry/publisher roots remain 176/21 processed instructions. Real
entry-target readbacks, switching and restoration pass before and after the
new stage. The deny, allow and aligned graphs verify at 6, 8 and **11**
processed instructions, with two functions each. Updates reuse their code;
only table/operations bindings change. No version lookup enters a policy
call, which still uses Linux's existing `vm_ops->may_split` slot.

After source and table handles close, the unused deny graph disappears from
the program registry while the allow and aligned graphs remain held by
their active VMAs. Both groups still exercise their policies, then unmap.
All three registry lookups then return `ENOENT`. This checks view ownership
and retirement independently of the separate RT entry graphs, whose older
retention rules remain unchanged.

For the aligned policy, callback-plus-loop medians are **2.764 ns aligned /
2.471 ns unaligned compiled**, versus **1.826 / 1.826 ns native**. Each
argument class pools 640 windows of 1,024 calls across both groups. Dedicated
unsplit VMAs supply valid arguments at both alignments; lookup and locking
precede the timed loop. These are window averages from one resident code
copy per version, not individual-call tails, whole-syscall costs or causal
comparisons with earlier code copies. The original 71-byte `__split_vma`
caller prefix is byte-identical to the preceding image: zero added per-call
version-selection instructions. Policy computation and stock JIT costs remain.

The native diagnostic carrier adds only an oracle for version two; the
existing invalid-version control now uses `UINT_MAX`. Native attachment and
rebinding remain experimental. Only publication and policy bodies execute
as verified eBPF; page-cache/COW code remains native Linux. This is an
intentional scalar-argument policy change, not a VMA-field-reading policy,
a demonstrated workload speedup, general direct-call routing or adoption
in RT's full current workload.

Raw image: `results/pp-aligned-image-20261016-01/`; paired execution:
`results/pp-aligned-20261016-01/`. The focused build compiles two native C
objects and uses ordinary Linux linking, with no whole-image eBPF batch or
kernel/verifier/budget change. The retained stamp is Linux 7.1.8 #6,
Clang/LLD18.1.3, CONFIG_NET=n, older pair-entry API and historical
2,048-subprogram cap; tiny graphs do not establish pristine upstream-budget
admission. The removed borrowed BTF encoder was replaced by a fresh upstream
pahole 1.31 build; exact source, binary/libraries, build output and version
are retained with the image. The builder now requires its encoder path.
The unchanged SDK remains in `results/pp-rt-image-20261016-04/native-sdk.tar.gz`.

[Outcomes](../../archive/experiments/pp-process-versions/aligned-data/aligned-outcomes.csv), [phases](../../archive/experiments/pp-process-versions/aligned-data/aligned-phases.csv),
[policy results](../../archive/experiments/pp-process-versions/aligned-data/aligned-policies.csv), [costs](../../archive/experiments/pp-process-versions/aligned-data/aligned-costs.csv),
[programs](../../archive/experiments/pp-process-versions/aligned-data/aligned-programs.csv), [lifetimes](../../archive/experiments/pp-process-versions/aligned-data/aligned-lifetime.csv),
[RT journal](../../archive/experiments/pp-process-versions/aligned-data/rt-integration.csv) and [requests](../../archive/experiments/pp-process-versions/aligned-data/requests.csv)
reproduce through `aligned_report.py --run results/pp-aligned-20261016-01
--image-run results/pp-aligned-image-20261016-01 --out <directory>`.
`rt_run.py --aligned-mappings` rebuilds the focused controllers/worker and
one new policy, using the retained original objects. All fifteen prior
original-caller CSVs still reproduce with the extended reporter.

After evidence commit `c717288ec` reached origin/main, the owned build tree
was removed with no live cwd/file/mapping references. The
[retirement extract](../../archive/experiments/pp-process-versions/aligned-data/build-retirement.csv) records 495,083,520
allocated bytes removed. Exact image, encoder source/tools and execution
inputs/output remain compressed; no `.build/pp-*` tree remains. Raw record:
`results/pp-aligned-20261016-01/build-retirement.json.gz`.
