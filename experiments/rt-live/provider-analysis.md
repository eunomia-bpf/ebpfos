# Resolve needed compiled providers before on-demand activation

**Functions linked in place:184 together (+2), kernel/sched143 plus41 across11
other modules; canonical BusyBox membership51/1,012 (+2).** The new entries are
`account_system_time` and `place_entity`. These are installed bindings, not
observed execution counts. Individual hits, function return/state differentials
and per-call median/tail costs remain unmeasured. No new timing study runs.
[Module counts](provider-data/modules.csv), [all functions/cost cells](provider-data/functions.csv).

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
own source authority. [Provider selection](provider-data/providers.csv),
[owner-row preservation](provider-data/provider-fields.csv).

All four selected missing definitions are found. Two components emit and then
load at their real entries. The other two continue to refuse through the
existing read-only ABI audit: `can_vma_merge_right` uses a specialized scalar
packet for `is_mergeable_anon_vma`, whereas the provider exposes its restored
C ABI. Its shared private read helpers also have incompatible one/five-argument
versions after earlier compaction. `internal_add_timer` has a Fast calling
convention at the `calc_wheel_index` call, while the provider is C. No cast,
calling-convention override or ABI check relaxation hides these mismatches.
Those originals stay native. [Exact source hashes and refusals](provider-data/candidates.csv).

The first publication wave installs all182 previous entries. The next ready
wave installs both new entries under one journal; peak occupancy reaches184.
Both waves update their independently loaded versions and restore in reverse
order. Invalid later-wave preparation is rejected while earlier bindings are
checked unchanged. All2,932 entry-byte observations pass, including the final
restored native prefixes. [Progress](provider-data/progress.csv),
[journals](provider-data/journals.csv), [entry bytes](provider-data/entry-bytes.csv).

Three real four-vCPU/2GB KVM guests run native Linux separately, successful
activation and forced workload failure. The native arm completes two BusyBox
blocks. Compiled and failure arms each complete23 matching blocks; the positive
arm includes two begun after final cohort/version validation. The failure arm's
25-byte partial tail gets no complete-block credit. Both compiled arms restore
184 entries with zero controller errors, load refusals or kernel fault
signatures. CPU hotplug, eight RR workers, nine interval checks and the common
file/console/process/signal workload remain. TSC readbacks are retained without
collecting timing samples. [Arms](provider-data/arms.csv),
[bounded workload comparison](provider-data/workload.csv).

Actual JIT exports and machine-code dumps contain a direct E8 call from each
new root to its imported provider: `account_system_time`→`account_guest_time`
and `place_entity`→`avg_vruntime`. The loader fixture is outside these paths;
ordinary entry binding remains one five-byte JMP. There are no new per-call
locks, atomics, lookups, tickets, version tests or counters. The JIT/native
instruction counts remain62/22 for `account_system_time`,62/16 for
`account_guest_time`,203/98 for `place_entity` and128/50 for `avg_vruntime`.
The framework adds no call adapter, but frames, source checks and stock JIT
memory guards remain. These static counts are not nanosecond measurements or
full native-caller execution traces. [Code counts](provider-data/code-counts.csv),
[all dumped instructions](provider-data/instructions.csv),
[direct call targets](provider-data/calls.csv), [loaded extents](provider-data/jit-roots.csv).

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
