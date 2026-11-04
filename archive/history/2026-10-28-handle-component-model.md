> Historical snapshot before the October 28 documentation organization.
> Current guidance: [documentation index](../../docs/README.md). Original claims and evidence retain their dated scope.

> Superseded for replaced functions by [design.md](../../docs/design.md) (2026-10-25): functions are linked in place through journals, not invoked through executor roots and handle tables. Kept as the record of the handle runtime.

# Component model

A logical component is a stable object contract and its abstract state. Its
implementation is a package of **1..N independently loaded BPF programs**.
One program and its reachable BPF subprogram closure form one stock-verifier
unit; a package is the unit of publication. The object handle survives a
replacement even though its provider programs and epoch change.

## Load and admission

Each entrypoint is loaded and verified as its own `bpf_prog`. The loader keeps
only the subprograms reachable from that entrypoint; shared source functions
become separate copies in separate verifier units. The regression in
`tests/component-closure-entrypoints` exercises this closure extraction.

Root seals a component provider through `EBPFOS_IOC_ADMISSION_SEAL`. Admission
checks the program's actual type and component call ABI. A provider may use
BPF maps: the seal names every map the program actually uses, and the kernel
leases those maps exclusively for the provider. The stock verifier checks
instructions and map accesses. Admission does not require policy records,
signatures, image hashes, a frozen manifest or a project-specific verifier.
Privileged `BPF_PROG_TEST_RUN` remains available for diagnostics.

The call ABI depends on execution context:

| Context | Provider type | Frame | Call entry |
| --- | --- | --- | --- |
| Process, sleepable | `BPF_PROG_TYPE_SYSCALL` | 304-byte component frame with bounded writable result fields | `bpf_ebpfos_executor_root_call` or native `ebpfos_fops_route_call` |
| Non-sleepable | `BPF_PROG_TYPE_RAW_TRACEPOINT` | 96-byte, read-only argument frame; status is the program return value | native `ebpfos_irq_route_call` |

The component frame bounds are an ABI and memory-safety rule. Registered L1
kfunc sets bound kernel effects; ordinary safe BPF helpers remain available.
Root controls admission and publication. The kernel does not impose a
per-package capability ceiling or compare a new provider's declared authority
with the old provider's declaration.

## One publication per handle

Root submits a bounded list of admitted role FDs to
`EBPFOS_IOC_ROOT_PUBLISH`. The kernel prepares the whole immutable bundle and
atomically swaps one handle's active bundle pointer. A role resolves to one
admitted provider; distinct handles may publish independently. Native object
boundaries and BPF callers dispatch through the kernel's handle table. The
userspace runtime mirrors the epoch for control and diagnostics, never for a
live object's data path.

Before state transfer, userspace quiesces the handle. The kernel gate blocks
new process calls and waits for acquired epoch leases to drain. An IRQ caller
gets `-EAGAIN` while the gate is closed and must retain or quiesce its event.
Userspace exports an opaque state chunk, checks its contract schema, imports
it into the candidate and requests compare-and-publish. Each in-flight call
runs under one bundle and one epoch.

If admission, import or publication fails **before the pointer swap**, abort
reopens the old epoch. The old package has stayed active throughout. After a
successful publication, a later return to an earlier implementation is a new
prepared publication and state migration; consumed grants are not an undo
button. `tests/component-runtime-replace` exercises stateful V1→V2 and a
faulting V3 import in real KVM. `tests/component-irq-admission` exercises
continuous hard-IRQ calls across the gate and replacement with retained
events; its provider is stateless.

The earlier single-program successor image was a verifier stress experiment,
not the component runtime. Its results and exit reason are in
[`history/successor-retrospective.md`](successor-retrospective.md).
