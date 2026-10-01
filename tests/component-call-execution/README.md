# Real component call oracle

`run-kvm.sh <kernel-out> [mode]` boots a real KVM guest, loads a verified
component provider, admits it with an exclusive state lease when needed,
publishes its role through root-only `EBPFOS_IOC_ROOT_PUBLISH`, and invokes it
from an ordinary BPF caller using `bpf_ebpfos_executor_root_call`.

The default mode checks two inputs (35 → 5685 and 100 → 15750), the returned frame,
provider status, epoch and a wrong-role `-ENOENT` with no provider entry. `noop`
checks that an entered provider which writes no output is rejected by the
caller contract. `nontail` checks caller continuation after the provider
returns. `canonical-nsecs` accepts an explicit resolved LLVM path for the
source-derived `nsecs_to_jiffies64` body. It does not depend on the removed
successor generator or publisher manifests.

The authoritative current evidence is the raw guest output under the latest
`results/kvm-test-<timestamp>/` directory created by `make kvm-test`.
