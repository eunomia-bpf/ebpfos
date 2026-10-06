# Component runtime algorithms

`ebpfos_runtime.c` and `include/ebpfos_runtime.h` retain a host model of
component admission, epoch publication, state migration and rollback.
`ebpfos_control.c` is the generic control ioctl adapter. These are reference
implementations; the end-state runtime must itself compile to verified eBPF
with KOperations. Host tests do not establish that milestone.

Native function routes, caller marshalling, native imports, takeover and
arena compatibility pipelines were removed on 2026-10-06. Their reports are
in [history](../docs/history/runtime-before-end-state/README.md).

Run `tests/component-runtime/check.sh` for the transaction model and
`make component-closure-entrypoints-check` for component ELF/call linking.
The architecture and current oracle are [design](../docs/design.md) and
[implementation](../docs/implementation.md).
