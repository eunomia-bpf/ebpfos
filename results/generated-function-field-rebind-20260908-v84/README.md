# Generated function field replay, 2026-09-08

The generated radix-tree cache constructor field retained its old function
address after compiler layout changed. The runtime now records the exact
function and field when writing it; request migration rebinds that unchanged
field to the current compiler entry. This grants no pointer authority.

136 request tests pass, including sorted JSON serialization, ambiguous targets,
overrides, bounds and overlapping migration rejection. Actual frozen bytes
match v83, and replay changes only the certified eight-byte field at offset
9490880 from 0xffffffff903b1e10 to 0xffffffff9036f448. The complete CPU1 request
contains the same replay and no uncertified legacy constructor fields.
Its canonical BPF program is byte-identical to v83; no unchanged KVM failure
was rerun. The last real four-vCPU compiler run is v82 and rejects cache+64
in slab_alloc_node because R6 is scalar. BusyBox has not executed.

Runtime generation exit 0 reports execution_ready=0; request generation exit 0
is packaging validation, not upstream admission or workload success.
The initial dictionary-order certificate failure remains in
/tmp/opencode/v84-generated-function/request-cpu1.log; the corrected producer
and consumer hash canonical JSON and a regression covers manifest roundtrip.
