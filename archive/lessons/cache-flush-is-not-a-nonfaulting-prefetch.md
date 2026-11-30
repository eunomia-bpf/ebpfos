# Cache flush is not a non-faulting prefetch

Unchanged data bytes do not describe a cache instruction's address-fault or
permission behavior. Treating flush and prefetch as one harmless hint would
discard effects that native Linux can observe through recovery paths.

## What happened

On 2026-10-10 [ceec01bc1](https://github.com/eunomia-bpf/ebpfos/commit/ceec01bc1)
published the native control and its [measurement CSV](../../experiments/proto/archive/native-abi/cache-hint-fault-contract/measurements.csv).
The [cache-operation prototype](../../experiments/proto/archive/native-abi/cache-hint-fault-contract/analysis.md)
executes 320 native calls, including 160 actual hard-timer callbacks, in
a real KVM AMD guest. PREFETCHT0 and PREFETCHNTA complete all 128 calls
without faults, including 64 unmapped/noncanonical-address calls. CLFLUSH
completes all 32 mapped calls—including 16 read-only calls—but faults on
all 32 invalid-address calls. Byte load/store controls distinguish readable,
writable, absent and noncanonical operands using the same recovery setup.

## Root cause

No CLFLUSH call changes the observed data bytes. That does not remove its
address-fault effect or make it interchangeable with a prefetch hint.
Likewise, cache writeback does not require the selected virtual mapping's
byte-store permission: the read-only byte-store control faults while flush
succeeds. Successful prefetch cannot grant dereference authority; the load
control faults at the same invalid addresses.

The [primary CLFLUSH reference](https://cdrdv2-public.intel.com/812383/253666-sdm-vol-2a.pdf#page=272)
specifies byte-load permission checks and cache writeback/invalidation. The
[prefetch reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=404)
describes an implementation-dependent hint. Compiler effects must retain
address faults, permissions and cache effects separately from changes to
data bytes. This supplies no product fix or new verifier permission.

The README analyzes `results/px3-cache-hint-fault-contract-20261010-01/`;
its adjacent [CSV](../../experiments/proto/archive/native-abi/cache-hint-fault-contract/measurements.csv)
retains all calls. There are 64 traced page faults and 48 noncanonical
recoveries without page-fault traces; #GP is specified by the contract but
was not separately traced. Full register/flag, page, guard and context checks
pass. Compressed raw remains retained. Cache placement, completed writeback,
persistence, ordering, user addresses, NMI and BPF replacement are unmeasured;
timing outlier causes remain untraced.

## Options and trade-offs

These alternatives are inferred from the measured contracts. Dropping both
operations because bytes remain unchanged is cheap but loses the flush's
recovery behavior and unmeasured cache effects. Replacing them with a byte
store adds write-permission requirements: the read-only controls already
disprove that equivalence. A byte load models the measured access permission
and fault distinction, but supplies no cache writeback/invalidation behavior
and would fault where the prefetch controls do not. Preserving each machine
operation and its source recovery contract takes more effect-analysis work
but fits [Design P1/P4 and KOperations](../../docs/design.md): exact instruction
semantics rather than permission inferred from final memory.

The stock verifier must receive the actual operand contract; a successful
prefetch is no pointer authority. No BPF form was loaded, and native windows
include observation/recovery work without a completion fence. These data
therefore select no fastest lowering and establish no writeback, persistence
or ordering completion. [Producer scope and timings](../../experiments/proto/archive/native-abi/cache-hint-fault-contract/analysis.md).

## Decision and rule location

The [prototype](../../experiments/proto/archive/native-abi/cache-hint-fault-contract/analysis.md)
keeps separate hint, flush, load and store controls, with task and actual hard
interrupt observations. No product repair or verifier permission is claimed.
[Design Compilation, Verification and Safety](../../docs/design.md) owns faithful
instruction/effect lowering; the required compiled operand and recovery
contract remains open.

## Notice it early

Cross readable, writable, absent and noncanonical operands. Retain recovery
status and fault frames along with full registers, flags and bytes; successful
hint execution alone misses the distinction. Trace exception vectors directly
before promoting the observed noncanonical recovery to a measured vector.
[Retained observations](../../experiments/proto/archive/native-abi/cache-hint-fault-contract/measurements.csv).

## Related lessons

[Faults affect later stores](fault-status-store-effects.md),
[read-only aliases remain mutable](read-only-alias-not-immutable.md),
[source memory effects](machine-flags-and-atomicity.md).
