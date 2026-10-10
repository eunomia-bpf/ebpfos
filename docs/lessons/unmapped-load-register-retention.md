# Fault recovery does not supply a result value by itself

The native faulting-load prototype exercised actual vmalloc guard-page faults
in KVM: 56 cases, zero mismatches. Type-3 recovery skipped the status-clear
instruction and retained the pre-load destination, including a nonzero
sentinel. Zero on failure came from explicit initialization, not a universal
exception-handler rule. Seven type-20 loads crossing into the unmapped page
instead reconstructed 1–7 readable bytes; a wholly unmapped first word was
not tested because it violates that handler's precondition.

The existing exception-table-type lesson still applies. A value/status
contract must describe register initialization, continuation and entry type;
recovery does not create read authority. Rules remain in `docs/design.md` P4
and the assembly/exception compilation architecture.
Evidence: `experiments/proto/faulting-load/README.md`, compressed raw output
in `results/px3-faulting-load-20261010-01/`.
