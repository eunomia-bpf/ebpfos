# Native-signature refusal class: current pipeline baseline

Raw: `results/rt-signature-20261019-01/`. All93 remaining native-signature
refusals outside argument0 are selected together:42 argument2,34 result and17
argument1. Shared intake retains92 current WK runtime358 complete-admission
offers;exact_lock has no current offer andremains explicitly refused. Every
consumed entry/compiler tool is rebuilt from committed6d0e45f3a,LLVM18.1.3,
against the retained ed435a749 SDK andexisting71-declaration image. This is a
scoped entry replay,not a whole-image compiler run or a causal single-rule test.

Shared prepare emits6. Actual separate native/replacement KVM offers all93
through the common named service:all6 candidate loads refuse. Four fail memory
bounds(bpf_cpumask_clear_cpu,bpf_cpumask_set_cpu,ex_handler_bpf,ident_pmd_init);
next_signal andspurious_kernel_fault_check fail anonymous-record candidate
matching. Current native read-pointee recovery restores one argument of each
of these six. Stronger pointer/span requirements remain unchanged.
[Every outcome](../../archive/experiments/rt-live/signature-20261019-01-data/outcomes.csv),
[actual refusal classes](../../archive/experiments/rt-live/signature-20261019-01-data/refusal-classes.csv).

The active set stays empty through all four named commands;both rollback
requests retain genuine -ENOENT. Six foreground windows match native and
268 native plus1,522 compiled BusyBox process-census checks pass across all
five compiled command phases. **New links0;checked union3,544/260 witnessed**
uses the current WK read-only baseline(two names above the preceding RT
snapshot are concurrent work). No candidate executes,no per-call timing or
individual equivalence is claimed.
[Checked transactions](../../archive/experiments/rt-live/signature-20261019-01-data/live/readback.csv),
[workload checks](../../archive/experiments/rt-live/signature-20261019-01-data/background-summary.csv),
[headline](../../archive/experiments/rt-live/signature-20261019-01-data/headline.csv),
[bounded guest throughput](../../archive/experiments/rt-live/signature-20261019-01-data/throughput.csv).

Existing native-pointee35 andargument-requirement24 host controls pass. The
newer single-scalar-record control fails to compile against this older pinned
SDK because it predates cell_single_scalar_record_register;the failure is
retained separately,not reported as a verifier failure or test success. This
class emits only scalar-result candidates;their actual loader failures above
remain authoritative. No kernel/verifier/budget change occurs in this baseline.
[Controls](../../archive/experiments/rt-live/signature-20261019-01-data/controls.csv).

The next generic repair targets unnecessary anonymous-pointee reconstruction
for an already untrusted zero-extent address input. It must retain untrusted
probe-only reads andall qualifiers,not manufacture anonymous nominal identity,
valid memory or ownership. Broad mutable-state PoC6,PoC5 andcomplete pipe/allocation
units remain open. Two RT build roots remain below3GB;the current inputs are
active andwill be retired after the completed step is pushed.

## Preserve anonymous probe-only address inputs

The two actual anonymous-candidate failures above motivate a cold binding rule.
A verified `void *` input with only arg:untrusted(andoptionally arg:nonnull)
is a zero-extent,read-only,probe-only address. It acquires no object,writable
bytes or lifetime. A native unqualified pointer may supply those same bits;
qualified user/percpu/RCU targets,typed compiled targets,stronger contracts and
pointer returns do not enter this rule. Existing context/argument compatibility,
independent global verification andprogram lifetime checks still run. No
verifier semantics,budget,instruction family or per-call path changes.

The compiler preserves original erased untrusted formals for anonymous native
records rather than forcing a named-kernel candidate lookup. Named records
andwriter views retain their previous recovery. Sixty host controls pass:
23 against the actual new cold helper,37 over pointee recovery,including the
anonymous-address/anonymous-writer distinction. Every tested instruction,
source signature andannotation remains. A first control expectation incorrectly
excluded the already-supported native-pointer-to-scalar input;the corrected
control retains that old behavior andthe initial failure remains raw.
[Controls](../../archive/experiments/rt-live/signature-20261019-01-data/address-controls.csv).

Kernel bb9c7a44d is pushed before the parent gitlink. Image/KVM replay is still
pending at this code checkpoint;current admitted/linked gain remains0. The
first image command used a frozen kernel SDK without its own Git repository
andfails kernel-pin lookup before compilation. The actual framework image
entry is repeated from the repository,with the frozen native-linker tool tree
passed explicitly;the failed command remains raw. The corrected build freezes
current committed kernel bb9c7a44d atop0b2271a7e,so it also includes previously
landed changes beyond the older baseline ed435a749. Subsequent KVM results must
identify that image refresh rather than attribute everything to one patch.

## Matched current-image KVM result

The repaired image is built from kernel bb9c7a44d with1,011 native archive
replacements and4 added L1 units. Its first controller disappears during linking
without a final receipt;the cause is unknown(cumulative oom_kill28 does not
attribute this event). The shared image command resumes the successful native
compile receipts into a fresh output andfinishes. No whole-image eBPF batch runs.
Both compiler arms then prepare the same92 retained offers against this one
image,including its actual native_inline.o,andthe complete93-name catalogs
keep exact_lock's missing-offer refusal. Each arm runs a separate native oracle
andcompiled guest concurrently,with4GiB per guest.
[Image identity](../../archive/experiments/rt-live/signature-20261019-01-data/image-identity.csv).

The before arm reproduces all6 actual loader refusals:4 memory bounds and2
anonymous BTF candidates. The repaired arm admits andlinks **next_signal and
spurious_kernel_fault_check together**,through the shared named command:
**2→0→2→0**. All10 entry-byte checks pass,all4 replacement targets decode,andboth
original entry prefixes restore;controller errors0. Each arm has6 native-equal
BusyBox workload windows. This checks the compiler repair on a matched new
image;the older image baseline alone is not a causal one-kernel-patch comparison.
[Pair](../../archive/experiments/rt-live/signature-20261019-01-data/image-pair.csv),
[all93 repaired outcomes](../../archive/experiments/rt-live/signature-20261019-01-data/image-after/outcomes.csv),
[checked readback](../../archive/experiments/rt-live/signature-20261019-01-data/image-after/live/readback.csv).

**Checked linked union3,544→3,546;witnessed total stays260.** Scheduler296 and
BusyBox-path160 remain unchanged;neither new name belongs to those cuts.
Removable counters record0 calls for both symbols despite regular signal
traffic. Ordinary-path execution,individual differential andper-call median/tail
remain unmeasured. No native de-inlining or test-entry call is introduced.
The workload differential does not establish equivalence of unexecuted bodies.
[Per-function results](../../archive/experiments/rt-live/signature-20261019-01-data/image-after/live/functions.csv).

The ordinary application blocks SIGUSR1 anduses64 one-at-a-time parent/child
signal deliveries with pipe acknowledgements per completed round. Before:
627 native plus2,571 compiled rounds pass. After:604 native plus3,307 compiled
rounds pass,including every command phase;454,976 signal deliveries are checked
across both pairs. All failures remain fatal to the background workload and
the shared batch checker. This uses the common --background-workload and
--workload-file interface,withno function-specific runtime configuration.
[Background checks](../../archive/experiments/rt-live/signature-20261019-01-data/image-background-summary.csv).

All6 candidate original .text sections andtheir authority tables are byte
identical across the two preparations. next_signal's64-byte verification-driver
section changes only argument construction:the old task-relative second
argument becomes the existing argument-map address. Its192-byte original body
is unchanged;the total executable extent stays256 bytes. The other5 complete
executable images are unchanged. No call-path instructions are added by the
cold binding rule. The36 single-scalar-record controls now also pass against
the actual new kernel header;the earlier old-SDK compilation failure remains
separate. [Object comparison](../../archive/experiments/rt-live/signature-20261019-01-data/image-object-comparison.csv),
[controls](../../archive/experiments/rt-live/signature-20261019-01-data/scalar-record-current-controls.csv).

The remaining91 outcomes are35 argument-two contracts,30 unsupported pointer
results,9 argument-one contracts,6 unresolved source/native ABI identities,
4 image-link stops,4 actual memory bounds,1 source-field stop,1 logical-result
layout and1 unavailable offer. All6 unresolved identities have real ELF symbols;
the combined source/native ABI reason does not justify calling them missing
native entries or crediting them through callers. No additional caller coverage
is established here. Stronger native input spans andpointer-result ownership
remain required. [Detailed refusal groups](../../archive/experiments/rt-live/signature-20261019-01-data/image-refusal-details.csv),
[native symbols](../../archive/experiments/rt-live/signature-20261019-01-data/native-entry-symbols.csv).

The repaired guest pair takes20.379seconds:353 new links/hour for staging,
boot,execution andexport only. Preparation plus the complete batch command is
78.659seconds:91.5 new links/hour,excluding host tool builds,the native image
refresh andthe other comparison arm. These are bounded scoped intervals,not
sustained throughput or per-call costs.
[Pipeline intervals](../../archive/experiments/rt-live/signature-20261019-01-data/image-pipeline-throughput.csv).

PoC5,mutable-worker/IRQ compatibility andcomplete pipe/allocation units remain
open;this generic runtime repair does not close them. Disk:six obsolete raw
image files,242,770,816 logical bytes,are retired after their earlier analyses
andCSV extracts are verified in origin/main andactive process/symlink references
are excluded. Two RT build roots remain below3GiB.
[Retirement](../../archive/experiments/rt-live/signature-20261019-01-data/retired-images.csv).

## Shared headline refresh and completed-output retirement

KVM result **b27d36992** is pushed. The resident WK headline had remained3,544
because its cached older runtime.link.named_cohort reader still used Python's128KiB
CSV field limit. Its actual traceback is retained in completed.tar.gz;the current
shared reader already supports complete command fields below the existing1MB
CSV table bound. RT makes the minimal generic reader fix directly:the watcher
now reloads when runtime/link/named_cohort.py changes,as it already does for its own
source. Five existing shared-cohort controls pass,including large actual-table
fields andfalse receipt negatives. No function acceptance rule changes.

A fresh read-only collection andthe resident refresh now both produce
**3,547 linked/260 witnessed**:our2 new names plus P's concurrent
__file_ref_put_badval. Scheduler296,BusyBox160 andVFS211 remain separate cuts.
The3,546 matched-pair total above intentionally uses its frozen baseline;
there is no additional RT link gain in the reader repair.
[Current scopes](../../archive/experiments/rt-live/signature-20261019-01-data/headline-current-scopes.csv),
[three additions](../../archive/experiments/rt-live/signature-20261019-01-data/headline-current-additions.csv).

After the KVM analysis andextracts land,5,630 completed build files totaling
652,264,456 logical path bytes are removed. The new actual boot image,BTF,
native_inline.o,compiler tools andsource SDK remain as next-step inputs;the
older image/SDK still serves shared consumers. Two RT roots remain:287MiB and
698MiB,both below3GiB. No canonical input or other workstream's tree is removed.
[Build retirement](../../archive/experiments/rt-live/signature-20261019-01-data/retired-builds.csv).

The completed raw directory is packed into results/rt-signature-20261019-01/
completed.tar.gz(44,030,175 bytes);9,994 expanded raw files totaling54,865,140
logical bytes are removed. Eight selected archive readbacks retain all93
manifest rows,both93-name catalogs,the4 commands with2 publications andfinal
restoration,three passing host control families andthe actual kernel pin.
The full compressed KVM/load/compiler receipts remain available in that archive.
[Expanded-output retirement](../../archive/experiments/rt-live/signature-20261019-01-data/retired-expanded-raw.csv).
