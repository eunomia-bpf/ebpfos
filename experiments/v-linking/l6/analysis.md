# L6: late binding of versions

The rule/cache runtime and the requested KVM controls pass. Versions have no
cgroup attachment. A verified context program chooses a prepared version set;
ordinary bpf_link creation, update, pinning, inspection and removal manage the
rule. The separate L3 cgroup publisher is removed. The image loader and component
client use a verified cgroup predicate instead.

A first-use resolver writes the existing table or callback pointer. Cached
calls use that pointer directly. Task tables rearm at return-to-user boundaries
after rule, cgroup, namespace and ancestry changes. Object and generated-slot
owners supply an existing quiet boundary and exclusion. Their retained decision
also owns queued code until the callback has returned.

The final repair handles a different inherited choice within the same epoch.
The former regression entered a selected syscall but reached the Native method
cached by a peer (`kvm-17-shared`). At the owner's existing mutex boundary,
`ebpfos_rule_cache_quiescent_inherit` now installs the inherited table/member.
It acquires existing leases and does not run the rule. Equivalent configurations
keep the pointer. A subsequent operation without an origin rearms the object's
own resolver. No new lock or choice check is inserted in the cached method call.

## Execution evidence

Raw output is retained under `results/latebind-l6/`; [results.csv](results.csv)
contains successful runs and the preceding failures.

| Run | Result |
|---|---|
| `kvm-19/run` | Cgroup and hash-mod-100 object canaries; inherited inner bindings; bpf_link update/removal; shared slots; real NET_RX NAPI, workqueue and timer callbacks; orphan resolution and rollback pass. |
| `kvm-19/shared-pointer` | A selected syscall reaches the shared object's selected method; the Native peer is restored. Four concurrent callers, split between Native and canary choices, each perform 64 calls under the existing owner mutex without changing the rule epoch. |
| `kvm-20-cli` | The production image loader selects verified eBPF syscall fixture exports through a verified cgroup predicate. Exec, Native peer isolation and rollback after a command exits with status 7 pass. |

The final fixture run executes 2,794 checks; the shared-pointer guest executes
2,197 checks, including repeated setup controls. These are execution counts,
not distinct proof obligations. The sampling predicate selects 11 of 1,000
objects; its configured probability is 1%, rather than a promise of exactly ten
objects. For both canaries, NAPI queues work which queues a timer, after the
originating rule has been removed. All three callbacks retain the selected
bodies. Subsequent operations use the original bodies. Orphan chains resolve
from their own softirq context.

`make test`: 1,672 host tests passed, 11 skipped; 351 compiler cases passed,
198 unsupported (`results/latebind-l6/make-test-inheritance-retry.log`).

## Cached dispatch cost

Each of 32 trials times 100,000 calls per arm, alternating order. Both arms use
the same compiled loop, the same object field and the exact same Native method
address. The selected arm uses a distinct, actually populated operations map
with two bound fields; it is not an empty selection.

| Median | Native | Cached |
|---|---:|---:|
| Wall time per call | 2.92233 ns | 2.90853 ns |
| CPU cycles per call | 10.12493 | 10.06649 |
| Retired instructions per trial | 2,404,794 | 2,404,794 |

The median paired instruction ratio is 1.000000208. The loop and target code
contain no additional cached-dispatch instruction. Wall times vary; these
samples establish the scoped cached-call comparison, not a universal latency
bound. Resolver work, owner-boundary handoff, queue bookkeeping, mutexes and
user copies are outside the timed interval. Whole-syscall and queueing overhead
are not claimed unchanged.

## Inputs and limits

The final inputs are `/workspaces/latebind-inputs/inheritance-v1`; the CLI inputs
are `/workspaces/latebind-inputs/cli-v1`, using that same kernel image. Kernel
build 13 uses protected baseline `b0fb7a37caa505845fe548608a0abc83352ab0d2` plus the
LATEBIND source overlay, Clang/LLVM/LLD 18.1.3 and kernel pahole 1.25. The fixture
uses the retained V-prepared pahole 1.31 encoder and `-fno-lto`; its split BTF
matches that image. The controller uses Clang 18.1.3. Config and raw logs record
the build flags. This does not claim execution of other workstreams' concurrent kernel
changes.

Rules are verified eBPF. The complete owner module, including its callback
bodies and control code, is source-built Native, a declared staged exception;
these are not verified Linux functions. The CLI syscall replacements are verified eBPF fixture exports,
not proofs of Linux's original syscall bodies. getpid/getppid lack actual BTF
FUNC records in this image and remain Native; getpgid/getsid use retained real
records. Missing records and earlier failed inputs were not fabricated or hidden.

The runtime requires real owner exclusion and a no-operation-in-flight boundary;
it does not infer or manufacture either. Adoption by other file, inode, socket,
scheduler or deferred-work owners needs their source/compiler lifetime admission.
Unchanged owners retain their existing Native paths. The generic table/member
protocol is not a proof of complete Linux lifetime coverage, co-running shared
state compatibility, or a whole-image admission gain. The version catalog holds
at most 32 prepared sets; alternatives may overlap within one rule, while
independent rules must own disjoint syscall roots and original tables.
