# Retaining migration command ownership across domain reuse

Cancellation and publication now require the token returned to their caller by
`ebpfos_migration_begin`, as advance already did. A delayed command from an
older transaction refuses before changing the current journal, cursor, exports,
binding or writer. This fixes a counterexample measured in separate native and
eBPF KVM guests on the live min/max component, using its 24→56-byte layout.

## The counterexample and repair

The earlier runtime retained the selected graph and journal in the migration
domain. That prevents an unrelated preparation from redirecting cancellation,
but its cancellation/publication ownership check read the token currently in
the domain. It did not receive the token saved by the command being executed.
A fresh transaction could therefore make an old command look current.

Each trial runs six original Linux min/max calls, closes admission and drains,
begins a transaction, saves its token, then cancels it with the current owner's
command. It begins another transaction selecting the **same candidate**, copies
one object, and executes the saved cancellation command. In run 01, all eight
old commands cancel the new transaction: the cursor becomes aborted and the
writer becomes available. No completed current source work is lost, but the
current transaction is cancelled by a command that did not begin it.

The test prepares another fresh transaction, copies all three objects, and
executes the saved publication command. All eight old commands commit that
new transaction and reopen admission. The existing advance API rejects the
old token throughout. Thus matching candidate identity, a closed binding and
a valid current writer do not bind a delayed command to its own transaction.
For example, trial zero saves token 23: old cancellation acts on token 25,
and old publication acts on token 27. Both guests reproduce these transitions.

The product C runtime now takes an explicit saved token: cancellation has five
BPF arguments, publication four. Their shared ownership check compares it to
the domain token before any changes, then checks current writer ownership,
phase, predecessor binding and admission closure. Publication passes that same
token into its internal failure cancellation. No new token allocator or control
map is needed: the existing non-wrapping writer generation supplies the token.
Its overflow refusal remains unchanged.

Run 02 repeats the schedule with the repaired API. All 24 delayed advance,
cancellation and publication commands return `ESTALE`, with **every current
normalized storage byte unchanged**. The current owner completes all eight
migrations and publications; six later Linux calls per trial use the selected
version and migrated values. The compiled runtime caller also keeps its token
across a held frame. Its explicit saved continuation is already protected from
domain reuse by independent execution/entry ownership; that regression is
rerun with the new engine API.

The fixture's saved-token field and command operations are test controls. They
invoke the actual compiled runtime functions, rather than model or bypass them.
The native test compiles the same C transaction policy separately and calls
unmodified original Linux functions through the named-field reference adapter.
The adapter is absent from the BPF graph; the compiled guest has no native
fallback. Current-owner test commands are serialized. This experiment does not
establish concurrent commands sharing one valid token or arbitrary task-frame
ownership.

## Executions and admission

All raw paths below are untracked under `results/`, with compressed commands,
exact source snapshots, compiler outputs, BTF/type reports, objects, guest
serial output, verifier logs, complete states and timings retained. Every run
boots native then eBPF in separate four-vCPU KVM guests.

| Raw run | Evidence per guest |
| --- | --- |
| `rt-transaction-token-20261012-01/` | Before repair: 8 legitimate cancellations, 8 stale cancellations accepted, 8 stale publications accepted, 8 stale advances refused; 8 publications, 73 observations, 96 Linux calls and 64 denied entries. |
| `rt-transaction-token-20261012-02/` | Repair: 8 legitimate cancellations, 24 stale operations refused without changes, 8 current-owner publications, 73 observations, 96 calls and 64 denied entries. |
| `rt-transaction-token-20261012-03/` | Grown-layout cancellation regression: 16 cancellations, 8 unavailable inverses, 8 publication-validation aborts, 8 later publications, 97 observations, 112 calls and 256 denied entries; no unsafe reopenings. |
| `rt-transaction-token-20261012-04/` | Migration-runtime handover regression: 8 runtime publications, 12 migration cancellations, 81 observations, 104 Linux calls and 128 denied entries. |

All runs have zero native/eBPF differences and zero unexpected failures. Run
01 deliberately expects the two unsafe acceptances; its zero diagnostic failure
count is not a safety verdict. The committed command table records the saved
and current tokens, results and actual changes. Complete storage observations
also distinguish changed cancellation/publication from unchanged stale refusal.
No other preparation failure or guest retry occurred in this step.

The pinned L1 image is Linux 7.1.8:
`.build/u-cpu-image-172/fixture-free-image/arch/x86/boot/bzImage`, SHA256
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
LLVM 18.1.3 and the restored 23-stage project pipeline compile only the selected
source, generated migrations and runtime closure. The verifier has the pinned
image's approved generic memory/argument checks and its unchanged 1,000,000
instruction budget. No kernel change, whole-image batch, custom verifier/JIT,
bytecode rewrite or canonical IR/BTF/image copy was used.

The repaired layout worker admits with **5,766** processed instructions and
its manager with **8,413**. Its loaded worker still has 1,573 BPF instructions,
6,954 JIT bytes and 20 functions. The handover regression admits all four roots;
its counts are recorded in the key CSV. The regression includes actual held
source calls and saved migration continuations, unavailable-inverse exclusion,
partial-export reversal and matching-token completion after recovery.

## Timing and evidence

| Run 02, eight samples, ns | Native min / median / max | eBPF min / median / max |
| --- | --- | --- |
| Refused delayed cancellation | 40 / 75 / 140 | 320 / 335 / 451 |
| Refused delayed publication | 40 / 50 / 80 | 340 / 350 / 400 |
| Current-owner export/binding publication | 70 / 155 / 460 | 410 / 435 / 610 |

Run 02 times only the command invocation, excluding diagnostic reads/reporting.
The publication row follows completed copies and times export/binding publication.
Compiled time includes one BPF test-run syscall; native time invokes C directly
inside its separate guest. Run 01's exploratory command timers include
observation/reporting and are not used for a performance comparison. Eight
samples provide no worst-case bound. Ordinary Linux call performance was not
remeasured; their code contains no runtime switching lookup or counter.

[README](README.md) gives reproduction. Committed extracts are
[key data](tokens.csv), [saved/current commands](tokens-commands.csv),
[timings](tokens-timings.csv), [before object states](tokens-counterexample-cases.csv),
[before complete storage](tokens-counterexample-storage.csv),
[repaired object states](tokens-fixed-cases.csv) and
[repaired complete storage](tokens-fixed-storage.csv), each below 1 MB.
The extractor compares complete native/eBPF state, transaction, command and
verdict tables, independently checks mutation/refusal and active-state retention,
and checks later retained-field equality and selected-version calls.

This adds transaction ownership to the known private min/max domain and the
compiled migration API. Both code and storage versions remain resident.
General layout users/allocators, escaped reference rebasing, source callback,
timer/work/operations registration idioms, all-context integration, independent
code patching/loading and executable-reference retirement remain open. These
finite schedules are counterexample and repair evidence, not a complete
switching proof or native TCP/RxRPC service measurement; canonical NET=n excludes
those callers.
