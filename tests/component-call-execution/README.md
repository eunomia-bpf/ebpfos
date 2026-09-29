# Real sealed component call, and the negatives it has to survive

`run-kvm.sh <kernel-out> <cert> <key> [mode]` boots the fixture in real KVM:
a component provider is loaded, sealed and published through the admission
chain, and a meta caller invokes it with `bpf_ebpfos_executor_root_call`.

```
default   COMPONENT_CALL_EXECUTION_PASS input=35 output=42 input=100 output=107
          epoch=1 provider_prog_id=1 invalid_target=ENOENT verifier=ADMITTED jit=EXECUTED
noop      COMPONENT_CALL_NOOP_REJECTED_PASS entered=1 output_size=0
          caller_status=-71 provider_prog_id=1 verifier=ADMITTED jit=EXECUTED
nontail   COMPONENT_NONTAIL_CONTINUATION_PASS input=35 provider=42 caller=49
          input=100 provider=108 caller=115 state=10 verifier=ADMITTED jit=EXECUTED
canonical-nsecs COMPONENT_CANONICAL_NSECS_CALL_PASS input=8000000 provider=9
          caller=16 input=40000000 provider=18 caller=25 state=10
          verifier=ADMITTED jit=EXECUTED
```

`check.sh` is the host-side build/identity check and needs no kernel.

The `nontail` mode replaces only the caller object with the linked LLVM output
from `source_component_graph.py`. Its original caller body adds 7 after the
stateful provider returns, so the oracle distinguishes provider state from the
post-call live value instead of accepting a tail call or placeholder result.

`run-kvm.sh <kernel-out> <cert> <key> canonical-nsecs <successor.resolved.ll>`
authenticates the resolved LLVM against its image manifest, extracts the real
`nsecs_to_jiffies64` body, and inlines it into a separately admitted provider.
The caller makes the same real component call and continues afterward. This
proves one canonical scalar component path, not BusyBox or general successor
publication.

## What the default mode establishes

A real generated call runs end to end: verifier-admitted provider, sealed
descriptors bound to the exact ELF, published binding, executed JIT, and the
provider's output and status returned through the caller's frame. Two different
inputs are asserted (35 -> 42 and 100 -> 107), so a constant or cached answer
cannot pass; the caller's read-only half must come back unchanged; and the
invocation counter is compared before and after the wrong-role call, which must
return `-ENOENT` without entering any provider.

## What the `noop` mode establishes

`provider-noop.bpf.c` is admitted, sealed, published and **actually entered**,
and it returns the exact status the caller expects (`0x2a`) while writing nothing
into the call frame. That is the callee-side shape of a `bpf_ktime_get_ns`
substitution, and the run asserts acceptance rejects it: the caller's frame
contract fails with `-71` and `output_size` stays 0.

`entered=1` is the load-bearing part. It comes from
`EBPFOS_IOC_ADMISSION_RUNTIME_INFO` and distinguishes "the provider ran and
produced nothing" from the `-ENOENT` case, where no provider is entered at all.
Without it, a status-only mimic and a missing binding would look alike.

Only one root publisher is sealed per boot, which is why the mode is chosen per
run rather than by republishing inside one boot: the packaged records include a
`publisher-noop` manifest binding the no-op provider's content digest, and the
baseline records are untouched.

Evidence: `results/component-call-noop-rejection-kvm-20260919-base` and
`...-noop`.
