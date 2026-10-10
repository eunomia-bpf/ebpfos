# Cache flush is not a non-faulting prefetch

The [cache-operation prototype](../../experiments/proto/cache-hint-fault-contract/README.md)
executes 320 native calls, including 160 actual hard-timer callbacks, in
a real KVM AMD guest. PREFETCHT0 and PREFETCHNTA complete all 128 calls
without faults, including 64 unmapped/noncanonical-address calls. CLFLUSH
completes all 32 mapped calls—including 16 read-only calls—but faults on
all 32 invalid-address calls. Byte load/store controls distinguish readable,
writable, absent and noncanonical operands using the same recovery setup.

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
its adjacent [CSV](../../experiments/proto/cache-hint-fault-contract/measurements.csv)
retains all calls. There are 64 traced page faults and 48 noncanonical
recoveries without page-fault traces; #GP is specified by the contract but
was not separately traced. Full register/flag, page, guard and context checks
pass. Compressed raw remains retained. Cache placement, completed writeback,
persistence, ordering, user addresses, NMI and BPF replacement are unmeasured;
timing outlier causes remain untraced.
