# Clean pipe component for Demo 1

`pipe.bpf.c` is one sleepable syscall BPF provider for the canonical
`ebpfos_component_call_frame`. Method 1 reads and method 2 writes the
map-held pipe byte stream. The kernel route supplies the current `iov_iter`
through a handle-scoped effect context; the provider uses bounded copy,
mutex and wait/wake L1 services. It does not retain a userspace pointer.

Compile once for V1 and once with `-DEBPFOS_PIPE_LAYOUT_V2` for V2. The
layouts in `state.h` hold the same abstract stream but put the bytes and
counters in different positions and widths. `import.bpf.c` writes bounded
chunks to a frozen map before publication. Host Clang compilation of both
layouts and both import programs passed; KVM verifier load and live
publication remain to run.
