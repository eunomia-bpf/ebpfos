# Pipe output-slot load candidates (2026-10-02)

The generic `table_output_slots.cpp` consumes the immediate return-use TSV,
then follows constant-offset caller-output pointer arguments through direct
calls in the same LLVM translation unit. At an alloca caller, it reports
pointer loads from the matching byte offset when the call dominates the load,
and names each direct call consuming that loaded pointer. The optional
`--table-output-slot-report` attaches these rows to `contract.yaml` as
`output_slot_sink_candidates`.

| `create_pipe_files` output slot | Forwarding | Dominated load uses |
| --- | --- | --- |
| byte 0, from `alloc_file_clone` | `__do_pipe_flags` argument 1 | `do_pipe_flags` and `do_pipe2`: `fd_install` argument 1; `do_pipe2`: `fput` argument 0 |
| byte 8, from `alloc_file_pseudo` | `__do_pipe_flags` argument 1 | `do_pipe_flags` and `do_pipe2`: `fd_install` argument 1; `do_pipe2`: `fput` argument 0 |

The result is six load-to-call candidates for two pipe slots. It establishes
exact pointer-slot offsets and call dominance in the saved Clang 18.1.3 IR;
it does not prove that the callee's store is the reaching definition at each
load. Intervening writes, aliases, path conditions, registration success and
file lifetime remain unresolved. This is static analysis only; no new KVM
execution or verifier admission is claimed.

Raw tool output and regenerated planner artifacts are under
`results/p-output-slots-20261002/`. A small IR fixture confirms the probe
excludes a matching-slot load before the forwarding call and includes the
dominated load at byte 8. After removing only the two new
`output_slot_sink_candidates` fields, the contract equals the prior one;
eight committed planner tables, including crossings and 337-candidate
coverage, are byte identical.
