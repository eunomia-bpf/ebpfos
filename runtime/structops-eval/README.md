# BTF-generated struct_ops route evaluation

## Result

**Keep the L1 handle route for `drivers/char/mem.c` and `dummy`.** The pinned
kernel exposes both ops-table types in BTF, but registers neither as a BPF
struct_ops type. BTF-generated `.struct_ops.link` candidates compile, then
libbpf stops before admission because both `bpf_struct_ops_*` value types are
absent. Direct `BPF_PROG_LOAD` also returns `ENOTSUPP` for both callbacks.
Consequently struct_ops replacement, rollback and per-call time are **not
measurable for either target** on this kernel. The L1 route runs both targets
in KVM with fault fallback.

| Target | BTF type | Members | Candidate callback | Guest load |
| --- | ---: | ---: | --- | --- |
| `file_operations`, mem devices | 73475 | 34 | `read(struct file *, char *, size_t, loff_t *)` | `ENOTSUPP`: unsupported struct |
| `net_device_ops`, dummy | 84592 | 86 | `ndo_start_xmit(struct sk_buff *, struct net_device *)` | `ENOTSUPP`: unsupported struct |

`generate.py` reads `bpftool`'s raw and C BTF dumps and emits one
`.struct_ops.link` registration candidate per table, with its selected
callback's exact BTF signature. `probe.c` checks the guest's BTF and attempts
both a libbpf object load and direct `BPF_PROG_LOAD`.

These are BPF-side registration candidates. The kernel-side
`register_bpf_struct_ops` call also needs subsystem `.reg`, `.unreg`,
optional `.update`, and CFI stubs. BTF describes callback types but does not
define how a live mem file or dummy device adopts and releases an ops table.
Run the guest probe with:

```sh
runtime/structops-eval/run-kvm.sh .build/kvm-test-kernel-x86_64 results/structops-probe
```

Raw 4-vCPU, 1-GiB KVM output: `results/r-structops-20261001/probe-kvm-2/`.
Both registrations have `wrapper_id=-2`; both verifier logs say
`attach_btf_id ... is not a supported struct`. The kernel's generic
struct_ops registration has a 64-member ceiling, so the 86-member
`net_device_ops` table would also fail a new registration without changing
that stock structural limit. Its registration and any live-object binding
would require subsystem callbacks. No kernel changes were made for this probe.

## Argument types and live replacement

Struct_ops can pass BTF-typed kernel arguments to verified callbacks. These
candidates declare `struct file *`, `struct sk_buff *`, and
`struct net_device *` directly. Their load failure means trusted-argument
behavior for these two types was not observed in KVM. The L1 route instead
passes the bounded component frame and a stable handle; typed effect kfuncs
mediate access to live kernel objects. User buffers in `file_operations.read`
still need explicit user-copy semantics.

Stock `BPF_LINK_UPDATE` for struct_ops is conditional on the registered
subsystem's `.update` callback (`kernel/kernel/bpf/bpf_struct_ops.c`). Neither
target has a registered type or such a callback, so there is no target link
to update or roll back. Even where link update exists, state export/import
and drain are separate concerns. L1's per-handle gate, migration and
compare-and-publish path passed `make kvm-test` 5/5 at
`results/kvm-test-20261001T135321Z/`; the mem and dummy KVM oracles also
observed fault fallback and successful component takeover.

## Per-call KVM timing

The optional `M3_STRUCTOPS_BENCH=1` and `M2_STRUCTOPS_BENCH=1` switches add
three 50,000-call `/dev/null` write batches and three 5,000-packet dummy
transmit batches to the existing real guest oracles. They measure
`CLOCK_MONOTONIC_RAW` around syscall loops after warmup. The table reports
the median of three batch ns/call values. All phases ran on the same live
object within each guest; the L1-native phase had the route attached but
selected Linux, and the L1-component phase selected the admitted source
provider.

| Operation | Direct native | L1 route to native | L1 route to component | Native route increment |
| --- | ---: | ---: | ---: | ---: |
| `/dev/null` one-byte write | 127 ns | 190 ns | 6,073 ns | 63 ns/call |
| Dummy 64-byte AF_PACKET transmit | 506 ns | 546 ns | 6,767 ns | 40 ns/call |

The component numbers include BPF program and effect-service work; they are
**end-to-end call time**, not isolated dispatch cost. Individual component
batches ranged from 5,076 to 12,929 ns for mem and 4,577 to 8,127 ns for
dummy on the shared host. The confirmed dummy run counted 15,100 component
entries and zero Linux entries during its timed phase. No struct_ops timing
number exists for these target types.

Mem raw output: `results/r-structops-20261001/char-bench/guest.log`
(4 vCPUs, 2 GiB, clean kernel `df1612176`). Dummy raw output:
`results/r-structops-20261001/net-bench-3/guest.log` (4 vCPUs, 2 GiB,
`596e8f0f5-dirty` kernel image). Image hashes, module vermagic and compiler
versions are in `results/r-structops-20261001/identities.txt`. The first
dummy attempt failed because its module vermagic did not match the image;
that raw failure is in `net-bench/guest.log`. A second run lacked a counter
assertion and showed unstable component timing; the reported third run added
the route counter check.

These measurements support retaining L1 for the two target tables today.
Struct_ops should be reconsidered only when the relevant kernel subsystems
register their tables and define update/lifetime behavior; BTF signatures
alone do not make an arbitrary live ops table replaceable.
