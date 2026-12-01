# All seven remaining instruction-registration refusals now link

Raw: `results/rt-instruction-context-20261018-01/`.

The same61-name scoped cut now links44 functions through the shared named
interface,up from37. All seven preceding instruction-registration refusals
clear:flush_tlb_one_user,is_endbr,and the existing CPUID,INVLPG,RDSEED64,
RDTSCP and reload-CR3 native service entries. The frozen checked union grows
3,462→3,469 linked,with seven unique additions. This is a union of scoped
cohorts,not one jointly active whole-image set. No whole-image eBPF batch runs.
[Headline](../../archive/experiments/rt-live/instruction-context-20261018-01-data/headline.csv),
[before/after](../../archive/experiments/rt-live/instruction-context-20261018-01-data/before-after.csv),
[all outcomes](../../archive/experiments/rt-live/instruction-context-20261018-01-data/outcomes.csv).

The real KVM pair exercises44→0→44→0,with220 decoded native-entry byte
checks and exact restoration of all44 original entry slots. Five replacement
workload windows match the separate native Linux window byte for byte. Both
guests use4GiB/four vCPUs,the same BusyBox/file/process workload and CPU3
offline/online work as before. All45 prepared entries are offered together;
unverified functions remain native. The source command delegates to the common
`tools/rt.py batch --interface named` service;no per-function setup or new
experiment runtime is added.
[Commands](../../archive/experiments/rt-live/instruction-context-20261018-01-data/live/named-commands.csv),
[entry bytes](../../archive/experiments/rt-live/instruction-context-20261018-01-data/live/entry-bytes.csv),
[workload](../../archive/experiments/rt-live/instruction-context-20261018-01-data/live/named-workload.csv),
[checked readback](../../archive/experiments/rt-live/instruction-context-20261018-01-data/live/readback.csv).

Kernel `ab1a7a3dd`,pushed before parent `1a7de18b4`,adds the missing cold
registrations for existing state-instruction descriptor/proof-service pairs and
the existing fault-load family. RT supplies this minimal generic L1 registration
piece directly. The same non-sleepable component predicate accepts checked raw
components and TRACING/BPF_TRACE_REPLACE components;ordinary observers,other
attachment types,sleepable programs and absent component metadata stay excluded.
The shared-hook filters stay neutral for unrelated IDs. Instruction bodies,
proofs,emitters,exception entries,verifier analyses,budgets and ordinary-call
logic are unchanged. Both configured kernel C units build and ten host predicate
controls pass. The common image command builds all952 required dependency
objects successfully,and links through Linux LTO,BTF and boot-image tools.
[Families](../../archive/experiments/rt-live/instruction-context-20261018-01-data/registration-families.csv),
[host controls](../../archive/experiments/rt-live/instruction-context-20261018-01-data/context-controls.csv),
[configured builds](../../archive/experiments/rt-live/instruction-context-20261018-01-data/configured-builds.csv),
[identities](../../archive/experiments/rt-live/instruction-context-20261018-01-data/identities.csv).

The image retains the same31 declared native entries;every linked-ELF ID/flag
pair resolves,and both runtime boots report count=31,registration=0,replacement=0.
All seven affected instruction BTF IDs resolve in the current image. The source
phase recompiles the original61 retained roots against that image:54 compile
and the same52 names complete source admission,with zero gains or losses.
Forty-five entries prepare. One source-admission KVM boot precedes the separate
native/replacement pair,three boots total. Source admission does not establish
entry compatibility;each offered object is loaded and verified again in the
running replacement guest before its cold entry check.
[Registry](../../archive/experiments/rt-live/instruction-context-20261018-01-data/native-registry.csv),
[image](../../archive/experiments/rt-live/instruction-context-20261018-01-data/image.csv),
[instruction IDs](../../archive/experiments/rt-live/instruction-context-20261018-01-data/affected-instructions.csv),
[admission comparison](../../archive/experiments/rt-live/instruction-context-20261018-01-data/admission-comparison.csv),
[source summary](../../archive/experiments/rt-live/instruction-context-20261018-01-data/source-summary.csv).

The first runtime-controller host build stops before boot because the freshly
archived SDK lacks generated bpf_helper_defs.h. The frozen kernel's standard
scripts/bpf_doc.py generates that header from its own UAPI. Resuming the same
source command with --from-phase run retains all61 catalog outcomes and the
verified triples,then completes the actual KVM pair. The failed recipe and
successful generated-header command remain in the raw run;no failed host
attempt receives execution credit. Nine shared source/handoff host controls
also pass.
[Host source controls](../../archive/experiments/rt-live/instruction-context-20261018-01-data/host-source-controls.csv).

The deterministic removable sample observes16 linked functions:14 have zero
calls;fpu__init_cpu_xstate and update_spec_ctrl have two compiled calls each.
Both were already witnessed in the baseline,so there is no new witnessed-entry
credit. Twenty-eight linked functions,including all seven new additions,are
unobserved. Publication at their real entries is established by the current
load acknowledgements and decoded branch targets;this workload establishes
no executed-body claim for those seven. Per-function equivalence and per-call
median/tail cost remain unmeasured. The joint workload differential is bounded
evidence,not a proof of each function or arbitrary shared-state interleavings.
[Attachments](../../archive/experiments/rt-live/instruction-context-20261018-01-data/live/sample-attachments.csv),
[counts](../../archive/experiments/rt-live/instruction-context-20261018-01-data/live/call-counts.csv),
[positive per-CPU counts](../../archive/experiments/rt-live/instruction-context-20261018-01-data/positive-cpu-counts.csv).

The remaining17 outcomes retain every refusal:seven unavailable entry patch
sites,five task_struct source/image layout mismatches,two missing image
bindings,one missing pointer-store field authority,one unbounded per-CPU
pointer calculation,and one cold entry_check(-91)without a finer acknowledged
diagnostic. None is bypassed. The current scoped instruction-registration class
is closed.
[Refusal classes](../../archive/experiments/rt-live/instruction-context-20261018-01-data/refusal-classes.csv).

The native/replacement guest stage takes32.361s,about779 unique new links/hour
within that stage only. Recorded host-controls start through checked report
extraction takes1,157.749s(19.30min),21.77 new links/hour,including image build,
tool setup,source/admission,the SDK repair and runtime pair;preceding diagnosis
and implementation are excluded. Neither rate is sustained workstream throughput or
per-call timing.
[Guest rate](../../archive/experiments/rt-live/instruction-context-20261018-01-data/throughput.csv),
[integration rate](../../archive/experiments/rt-live/instruction-context-20261018-01-data/integration-throughput.csv).

The existing per-function quiescence and rollback journals are unchanged;44
resident functions do not imply an atomic44-entry switch. Normal unlink and
rollback restore code bindings;no forced-failure guest or application-effect
rollback is demonstrated. No layout migration,different stateful per-process
algorithms,compatibility acceptance or usefulness win is claimed. PoCs5/6
remain unaccepted with their timeboxes closed.

The shared coverage reader confirms3,469 linked/264 witnessed,scheduler299/74,
VFS198/27 andBusyBox169/143. The BusyBox linked numerator rises168→169. The
current historical gap retains667 entry checks,337 missing native entries and
223 runtime refusals. Frozen offer classifications differ from each function's
latest observed refusal;the step table keeps that distinction. Missing-native
entry caller coverage stays separate and receives no own-entry execution credit.
[Current scopes](../../archive/experiments/rt-live/instruction-context-20261018-01-data/current-union.csv),
[historical gap](../../archive/experiments/rt-live/instruction-context-20261018-01-data/historical-gap-current-classes.csv),
[step](../../archive/experiments/rt-live/instruction-context-20261018-01-data/historical-gap-step.csv),
[remaining reasons](../../archive/experiments/rt-live/instruction-context-20261018-01-data/historical-gap-current-reasons.csv).

Execution evidence is pushed in `62597d59d`. Compact-only readback still passes
all44 bindings and220 byte checks. After that push,retired the completed RT
build(15,136 files,813,251,942 logical bytes)and raw tree(4,489 files,33,599,050
logical bytes). Own RT build roots now0;five current native image/configuration
inputs remain canonical,and existing source IR/manifest inputs are reused. No
live process named either retired tree as an input. Allocated path totals are
recorded separately,without a net-freed-disk claim. No execution is claimed
after retirement.
[Post-publication readback](../../archive/experiments/rt-live/instruction-context-20261018-01-data/post-publication-readback.csv),
[removed](../../archive/experiments/rt-live/instruction-context-20261018-01-data/retirement.csv),
[remaining inputs](../../archive/experiments/rt-live/instruction-context-20261018-01-data/retained-inputs.csv),
[retirement readback](../../archive/experiments/rt-live/instruction-context-20261018-01-data/retirement-readback.csv).
