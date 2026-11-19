# Component provider frame oracle

This fixture loads a component-marked sleepable BPF program and runs it with
the real 304-byte `ebpfos_component_call_frame` through privileged
`BPF_PROG_TEST_RUN`. It checks the provider's output, status, read-only input,
and wrong-callee negative controls. The verifier must reject writes into the
read-only half, writes past the frame, and atomics on `PTR_TO_CTX`. A map
reference is allowed at load; publication requires an exclusive state lease.

Run it in a real guest with:

```sh
tests/may-goto-loop-bound/run.sh <kernel-out> <new-result-dir> \
    tests/component-provider-oracle/probe_component_provider.c
```

The fixture tests the frame ABI. Handle routing, publication and rollback are
covered by `tests/component-call-execution` and
`tests/component-runtime-replace`, which the shared `make test` entry collects in queued `--guest` mode. No publisher
BPF program, frozen manifest or stage script is required.
