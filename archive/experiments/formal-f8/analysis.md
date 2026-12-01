# F8: execution-context certificates

## Question

Can link admission check execution contexts and resource obligations across
calls between eBPF and Native code, with no additional check in the running
methods?

## Setup

The generic C checker and V admission interfaces consume a finite source CFG
certificate for task, softirq, hard interrupt, NMI and boot entries. A complete
state includes blocking permission, interrupt state, locks, ordinary RCU scopes,
individual reference tokens and the saved interrupt stack. IRQ-shared locks
require interrupts disabled throughout ownership, including intermediate states.
Function calls and CFG edges match complete states; loops need no unrolling.
A token present at both function boundaries must stay held at every source
point and call continuation: release and recreation cannot preserve an
inherited lock, RCU scope or reference. Locally created tokens may still cycle.
The same form describes a Native source body. Opaque Native primitives provide
trusted effect and sleeping contracts.

The KVM guest uses Linux 7.1.8 from kernel commit
`765d0570f91dbc992406fa83b8534f383e6f3583`, with the retained image and BTF at
`/workspaces/ptview-inputs/{bzImage,vmlinux}`. The matched module SDK is
`/var/tmp/ptview-l8/{kernel-source,build}`. The guest has 4 vCPUs and 2048 MiB,
using `host,pcid=off,la57=off`. Clang/LLVM 18.1.3 compiles the BPF bodies;
pahole 1.31 produces the module BTF, alongside an image encoded with 1.25.
The prepared controller, module and objects are under
`/workspaces/formal-inputs/f8`; its only active build is `build/`.
`config.json` records the inputs and commands.

The original Native owner sleeps only on its task path. It borrows a real file
reference, takes the same spinlock with saved interrupt flags, enters an RCU
read scope, calls the selected method, then releases those resources. Its
other invocations run from a timer softirq and a hard hrtimer callback.
The selected eBPF methods call the original Native observer and return the
original argument plus an additional marker. The observer is already called
by the original methods; admission inserts no guard or call into a method.
The marker and argument/result checks distinguish actual eBPF execution from
Native fallback. The real file reference and interrupt state balance after
every operation and after detaching back to the original entries.

The unsafe alternatives call a Native helper that consumes the borrowed file
reference or exits the caller's RCU scope. Another variant exits and re-enters
RCU, returning with the same held bit but a different read scope. Every proposed body passes the
ordinary verifier before context admission. The complete caller certificate
then rejects the unsafe composition before publication; these bodies are never
invoked. The active link revision and selected programs remain unchanged.
The per-entry extract records source-context option D and the Native effect
assumptions, alongside the actual verifier tier.

## Results

| Check | Result | Evidence |
|---|---|---|
| Complete-state calls, joins, loops, references, nested interrupt saves and blocking rules across entry contexts | Pass | `results/formal-f8/focused-continuity.log`, `focused-final.log` |
| IRQ-shared lock rejects temporary interrupt enable, missing exclusion on acquisition and an invalid opaque Native effect | Pass | `results/formal-f8/focused-continuity.log` |
| Inherited lock, RCU and reference continuity, including a loaded RCU exit/re-entry alternative | Pass | `results/formal-f8/focused-continuity.log`, `results/formal-f8/kvm-8/` |
| Lean finite checker, unmediated call stack, context preservation, call and return obligations, sleeping and IRQ-shared exclusion | Pass | `results/formal-f8/formal-continuity.log` |
| Real task, timer softirq and hard hrtimer paths, eBPF-to-Native calls, caller resource balance and original-entry restoration | Pass | `results/formal-f8/kvm-8/`, `kvm-8.log` |
| Unsafe reference/RCU effects refused after ordinary verification; active selection preserved | Pass | `results/formal-f8/kvm-8/run/{checks.csv,programs.csv}.gz`, normal verifier logs in that run |
| Required full host and compiler suite | Pass | `results/formal-f8/make-test-retry.log` |
| Formal paper builds | Pass | `results/formal-f8/paper-continuity.log` |

The CSV retains the failed and passing guest runs. The initial guest attempts
failed at kernel entry publication with EPROTOTYPE: the controller paired its
unsorted target names with the component library's sorted program ordinals.
Ordinary verification and the context certificate had succeeded. Resolving the
program by its canonical source member name fixes that binding error. The
failed attempts remain evidence of the error, not successful execution.
Preparation failures while investigating it also remain in the raw logs.
No kernel ABI or verifier rule was changed by this fixture repair.

The first full suite encountered a stale generated test UAPI header while
building libbpf (`BPF_BTF_SOURCE` absent). Refreshing that cache from the current
kernel header repairs the build input; the failed run and restart reason are
retained. An invocation of the paper build without the prepared tectonic path
also failed before compilation; the explicit prepared tool path succeeds.
The next full suite passed compiler tests, but its host collection aborted
when another workstream added a test during parallel discovery. No host result is
claimed for that attempt; the complete suite was restarted.

## Limits

This is context typing for complete supplied source certificates, not automatic
extraction of arbitrary Linux call graphs. The producer supplies actual entry
contexts, full CFG and call coverage, source resource identities and truthful
opaque Native effects, including continuity of inherited tokens. BTF prototypes alone do not establish an entry's
interrupt context or an implicit Native effect. Calls used in several contexts
receive certificate variants without duplicating executable bodies. The C
checker implements the Lean specification; it is not extracted or proved
correct against the C implementation. Compiler/JIT correspondence is also a
premise. Arbitrary Native bodies are not independently verified by this result.

KVM executes task, softirq and hard interrupt entries. NMI and early/ready boot
rules have static tests and Lean examples, without a guest execution claim.
The observer's RCU debug predicate can be conservative; source scope and the
Native owner remain the underlying premise. This result does not establish
global deadlock freedom, all interrupt nesting protocols, termination or an
automatic promotion of verifier option D. The retained guest image is the
stated kernel revision, rather than an unexecuted claim about newer changes
from other workstreams. No whole-image measurement was run.

V's existing privileged interfaces retain their original obligations when a
certificate is omitted. Supplying metadata checks a composition after code
loading and before publication or update; it does not grant verifier authority,
change a program tier or replace the upstream verifier. A verifier rejection
still belongs to the trusted eBPF tier. The real guest proposals here all pass
the normal verifier.

## Conclusion

The finite certificate checker, V admission calls and Lean typed-call theorem
establish the declared context and resource obligations under the stated
source and Native assumptions. Real task, softirq and hard interrupt execution
preserves those obligations for the compatible version; the checker prevents
unsafe reference, RCU consumption and RCU recreation changes from replacing it. Ordinary methods execute
without added checks.
