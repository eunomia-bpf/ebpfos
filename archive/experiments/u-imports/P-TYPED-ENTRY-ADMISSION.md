# Typed entry admission from P's x86 IR (2026-10-02)

P's 37-object cut leaves three Workstream U ELFs after transitive C compile-in.
The prior guest run loaded no BPF program: `bad_file_open` was an untyped
`.text` entry, while `debugfs_noop_file_operations` and
`tracefs_file_operations` were map-only objects. Raw baseline:
`results/u-imports-guest-c-kvm-20261002/guest.log`.

I compiled the two source-defined `read` and `write` callbacks from P's
same-build x86 Kbuild IR with Clang 18.1.3 and generated file call-frame
wrappers. Both tables have an external `noop_llseek` callback; the diagnostic
packages select only published file-route method IDs `write=3` and `read=6`.
The original generated wrapper section, `syscall/ebpfos_component_call`, is
not recognized by this guest's libbpf. Diagnostic copies use the stock
`SEC("syscall")` program section with the same source method IR and frame
wrapper code. No kernel verifier or BPF instruction rewrite was involved.

The 4-vCPU KVM guest ran Linux `7.1.8-00193-g72237ebe70b9-dirty`, built with
Clang/LLD 18.1.3. Both diagnostic objects submitted `ops_provider` to the
stock verifier and loaded (`processed 51 insns`, `LOAD_RESULT 0` each):

| P object | Source callbacks | Import edges in those callbacks | Guest load |
| --- | --- | ---: | --- |
| `fs/debugfs/file.c_debugfs_noop_file_operations` | `default_read_file`, `default_write_file` | 0 | verifier pass |
| `fs/tracefs/inode.c_tracefs_file_operations` | `default_read_file`, `default_write_file` | 0 | verifier pass |
| `fs/bad_inode.c_bad_file_ops` | `bad_file_open` | 0 | no published `open` frame adapter; not submitted |

Raw output and objects:
`results/u-imports-typed-entry-20261002/`; guest verifier log:
`results/u-imports-typed-entry-20261002/kvm/guest-syscall.log`. The first
guest log in that directory shows the original section-name rejection.
The build uses BTF from P's vmlinux; the guest runs a later kernel image, so
this is admission evidence for the two compiled callback bodies and frame
adapter, not proof of source/runtime layout identity. The guest did not call
the programs or replace native methods. This changes verified-program count
from 0 to 2 of 37; runtime donor dependency `D_L` is unchanged. Arena compat
is isolation, not verification.

The P vmlinux BTF has three equivalent `file_operations` records. The package
BTF reader now accepts duplicate records only when their size, member
offsets, and function prototypes agree; conflicting definitions still fail.
