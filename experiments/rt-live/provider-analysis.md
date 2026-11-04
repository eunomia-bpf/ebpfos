# Resolve needed compiled providers before on-demand activation

**Functions linked in place:184 together (+2), kernel/sched143 plus41 across11
other modules; canonical BusyBox membership51/1,012 (+2).** The new entries are
`account_system_time` and `place_entity`. These are installed bindings, not
observed execution counts. Individual hits, function return/state differentials
and per-call median/tail costs remain unmeasured. No new timing study runs.
[Module counts](../../archive/experiments/rt-live/provider-data/modules.csv), [all functions/cost cells](../../archive/experiments/rt-live/provider-data/functions.csv).

Raw: `results/rt-provider-closure-20261016-01/`; extract with
`python3 experiments/rt-live/provider_review.py --run RAW --out EXTRACTS
--native EXECUTION_VMLINUX`. This is a four-root closure repair derived from
previous actual `missing_compiled_body` refusals. It uses the retained BusyBox
025403 admitted-source archive and execution-compatible182-entry artifact
pool. There is no whole-image batch, native image rebuild, new KOperation,
verifier change or budget increase. The image retains its historical2,048
subprogram cap; these runs do not establish upstream256-budget admission.

The generic component builder accepts `--provider-manifest` containing normal
emitted artifacts. At the C-export stage it reads undefined symbols through
LLVM's symbol tool and finds exact-name providers in that manifest. The stock
LLVM linker imports only needed definitions, including their real compiled
callees, from each artifact's `component-final.bc`. Unrelated program drivers
and bodies are not imported. No Python IR rewrite, per-function adapter,
substitute body, new native registration or private data allocation is added.
The ordinary closure/undefined-operand/ABI audits, field checks and kernel
verifier still run on the resulting component. `ondemand_prepare.py` forwards
the same optional manifest for every root.

Imported provider tables already use execution-image coordinates. The builder
retains their existing owner rows only for definitions actually linked. It
neither assigns those permissions to the caller nor derives new permission
from a register ABI. The two admitted components preserve all six supplied
`account_guest_time` rows and both `avg_vruntime` rows, alongside the caller's
own source authority. [Provider selection](../../archive/experiments/rt-live/provider-data/providers.csv),
[owner-row preservation](../../archive/experiments/rt-live/provider-data/provider-fields.csv).

All four selected missing definitions are found. Two components emit and then
load at their real entries. The other two continue to refuse through the
existing read-only ABI audit: `can_vma_merge_right` uses a specialized scalar
packet for `is_mergeable_anon_vma`, whereas the provider exposes its restored
C ABI. Its shared private read helpers also have incompatible one/five-argument
versions after earlier compaction. `internal_add_timer` has a Fast calling
convention at the `calc_wheel_index` call, while the provider is C. No cast,
calling-convention override or ABI check relaxation hides these mismatches.
Those originals stay native. [Exact source hashes and refusals](../../archive/experiments/rt-live/provider-data/candidates.csv).

The first publication wave installs all182 previous entries. The next ready
wave installs both new entries under one journal; peak occupancy reaches184.
Both waves update their independently loaded versions and restore in reverse
order. Invalid later-wave preparation is rejected while earlier bindings are
checked unchanged. All2,932 entry-byte observations pass, including the final
restored native prefixes. [Progress](../../archive/experiments/rt-live/provider-data/progress.csv),
[journals](../../archive/experiments/rt-live/provider-data/journals.csv), [entry bytes](../../archive/experiments/rt-live/provider-data/entry-bytes.csv).

Three real four-vCPU/2GB KVM guests run native Linux separately, successful
activation and forced workload failure. The native arm completes two BusyBox
blocks. Compiled and failure arms each complete23 matching blocks; the positive
arm includes two begun after final cohort/version validation. The failure arm's
25-byte partial tail gets no complete-block credit. Both compiled arms restore
184 entries with zero controller errors, load refusals or kernel fault
signatures. CPU hotplug, eight RR workers, nine interval checks and the common
file/console/process/signal workload remain. TSC readbacks are retained without
collecting timing samples. [Arms](../../archive/experiments/rt-live/provider-data/arms.csv),
[bounded workload comparison](../../archive/experiments/rt-live/provider-data/workload.csv).

Actual JIT exports and machine-code dumps contain a direct E8 call from each
new root to its imported provider: `account_system_time`→`account_guest_time`
and `place_entity`→`avg_vruntime`. The loader fixture is outside these paths;
ordinary entry binding remains one five-byte JMP. There are no new per-call
locks, atomics, lookups, tickets, version tests or counters. The JIT/native
instruction counts remain62/22 for `account_system_time`,62/16 for
`account_guest_time`,203/98 for `place_entity` and128/50 for `avg_vruntime`.
The framework adds no call adapter, but frames, source checks and stock JIT
memory guards remain. These static counts are not nanosecond measurements or
full native-caller execution traces. [Code counts](../../archive/experiments/rt-live/provider-data/code-counts.csv),
[all dumped instructions](../../archive/experiments/rt-live/provider-data/instructions.csv),
[direct call targets](../../archive/experiments/rt-live/provider-data/calls.csv), [loaded extents](../../archive/experiments/rt-live/provider-data/jit-roots.csv).

This links immutable compiled dependency graphs. Importing a provider does
not increase the real-entry count: its original entry was already bound.
Changing that provider in a later update requires relinking its dependent
graphs; this step does not add late rebinding of internal direct calls.
Old graphs remain retained for suspended frames. Existing ftrace direct
publication and stop-machine completion stay unchanged. Entry rollback does
not undo source effects or establish physical code retirement/layout migration.

The retained no-provider diagnostic still refuses `account_system_time` for
its missing real callee. A dependent preparation then emits
`account_process_tick` using the new provider graph; this initial report gives
it no activation credit. Its separate execution follow-up must verify the
whole imported graph before counting its entry.

Follow-up retains184; no185th entry is claimed. Two more KVM guests offer
`account_process_tick` after the184-entry wave. Its full graph emits but both
loads refuse: the imported hidden `account_system_time` is checked as static,
its argument tag is unsupported there, and a subsequent read sees
`trusted_ptr_or_null`. The184 admitted entries still update and restore;
24/20 complete workload blocks match the same separate native oracle, with
a404-byte partial tail on forced failure. [Follow-up candidates](../../archive/experiments/rt-live/provider-dependent-data/candidates.csv),
[arms](../../archive/experiments/rt-live/provider-dependent-data/arms.csv), [workload](../../archive/experiments/rt-live/provider-dependent-data/workload.csv),
[entry bytes](../../archive/experiments/rt-live/provider-dependent-data/entry-bytes.csv).

A proposed second C-export pass restores imported providers' public visibility
using the existing compiler tool. Two further KVM guests show that this is
regressive: only183 bindings (scheduler142, BusyBox50) survive. Public
`account_system_time` now receives `mem(sz=2368)` and cannot forward it to the
typed `account_guest_time`. `account_process_tick` instead refuses because
fixed memory cannot erase typed write authority. `place_entity` still loads.
The proposal is withdrawn; the component builder and retained184 artifacts
stay exactly as in2192190fc. No inferred pointer fact, NULL assumption or
verifier relaxation repairs these refusals. [Rejected-proposal candidates](../../archive/experiments/rt-live/provider-public-data/candidates.csv),
[actual183-entry arms](../../archive/experiments/rt-live/provider-public-data/arms.csv),
[code](../../archive/experiments/rt-live/provider-public-data/instructions.csv), [journals](../../archive/experiments/rt-live/provider-public-data/journals.csv).
These diagnostic183-entry runs are excluded from the retained-path headline.

U/V handoff: compiled-global publication must preserve the actual nominal
object/argument relationship through this forwarding chain, along with its
write authority. A field table, matching pointer register shape or arbitrary
public-visibility change supplies no such relationship. Exact source/final IR,
field tables and pre/post-export inputs are retained in `followup-inputs.zip`;
actual stage commands and both versions' verifier logs remain under
`dependent-prepare/`, `public-prepare/`, `public-dependent-prepare/` and their
KVM directories. No source function-differential failure is inferred from
these admission failures.

Across all seven guests (one native, six compiled),8,786 entry-byte checks
pass. The rejected proposal's normal/forced arms restore183 entries after24/20
matching complete workload blocks; its forced tail is199 bytes. Every compiled
arm reports zero controller errors and no kernel fault signatures. Extract
the follow-ups with `provider_review.py --phase dependent` or `--phase public`.
No additional timing samples or individually observed source calls are added.

After both publications are pushed, retire **424,627,738 logical bytes** of
completed provider guest/preparation/diagnostic builds and the preceding
pushed scheduler-arrival raw. [Retirement](../../archive/experiments/rt-live/provider-data/retirement.csv).
Keep all184 current ELF/field pairs in `providers/current-functions.json`,
current KVM logs/JITs, `source-inputs.zip` and `followup-inputs.zip`, and the
earlier poison/native caller handoff plus distinct-version code evidence in
`prior-poison/`, `prior-native-callers/`, `prior-arrival-code/` and
`prior-arrival-inputs.zip`. Only two RT build roots remain; shared SDK/provider
and native images remain available. No active guest reads the removed files.

After the [checked C import step](c-import-analysis.md) is pushed, completed
bulk raw for this run is retired. Its committed extracts remain. The small
`source-inputs.zip`, `followup-inputs.zip`, prior source/code handoff directories
and the three first-version forwarding-refusal logs remain here for U/V;
185 current artifacts are retained by the successor. Its
[retirement record](../../archive/experiments/rt-live/c-import-data/retirement.csv) includes this bulk removal.
