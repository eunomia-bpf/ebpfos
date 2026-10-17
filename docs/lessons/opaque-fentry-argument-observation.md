# An opaque compiled argument refused a direct tracing-context read

The [application evolution study](../../experiments/eval/application-evolution/analysis.md)
first adds argument observations to an already working count-only fentry probe.
Its mmap root admits,but the separate observer refuses at PC54 with
`invalid bpf_context access off=0 size=8`,after42 processed instructions.
The earlier UNKNOWN reference-size warning is not itself the terminal error.
Raw:`results/wk-application-evolution-20261017T221944Z/kvm/memory-joined-counted/`;
[small failure receipt](../../experiments/eval/application-evolution/instrumentation-refusal.csv).

The compiled export's BTF does not give the tracer a complete argument type.
A count-only observer needs no argument access;its success did not imply that
`context[0]` was readable. The repaired diagnostic uses the existing stock
`bpf_get_func_arg` helper,then fault-aware CO-RE kernel reads. The helper/read
results remain checked. No pointer fact,body authority or verifier rule is
added. The separate counted guest records60,366 calls with0 read errors and0
eligible/changed hints. Its child-PID join proves both SQLite and pipe-client
engagement,zero hits in native phases/peers,and no mmap hits in the static
BusyBox exec jobs. No whole-subsystem conclusion follows.

The failed observer/source/object remain compressed. Observation is excluded
from pricing;the pricing controller remains byte-identical after conditional
instrumentation. Use an actual argument-reading load to check probe sensitivity,
and keep an instrumentation refusal separate from a rejected component body.
Measurement and unchanged verifier semantics remain governed by AGENTS.md.
