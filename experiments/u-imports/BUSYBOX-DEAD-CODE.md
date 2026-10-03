# Dead callback code after specialization (2026-10-03)

The whole-kernel runner now applies LLVM `globaldce` after
`ipsccp<func-spec>` on closures with constant callbacks. Specialization left
unused zero-instruction subprograms in some objects. For example,
`notifier_call_chain` contained an uncalled, zero-size
`__do_trace_notifier_run`; libbpf refused to open that object. The new pass
removes the dead symbol while preserving the called program.

Paired complete set: **990 exact BusyBox-traced function names**, same
Clang/LLVM 18.1.3 optimized IR and 4-vCPU KVM image (SHA-256
`6660ff9e18aa5198ba5b05c5bcc414f9516faea62114288feeb297a5d66e0697`),
same committed compiler revision `64033f76`, same form table and options,
and byte-identical checked entry map (`fde6b7b0501b4443a5999d3e9c79567a1c962c36db9a45e0e08e998975f416b2`).
The only pipeline difference was the extra `globaldce` pass. The run used
Ubuntu Clang and LLVM 18.1.3; both guest batches in each arm ended with
`F_GUEST_END` and QEMU exited successfully.

| Arm | BPF objects | Stock verifier admissions |
| --- | ---: | ---: |
| Control | 156/990 | 52/990 |
| `globaldce` | 156/990 | 53/990 |

`notifier_call_chain` is the only new admission. No compiled or admitted
function regressed. Other affected closures continue to fail the stock
verifier on invalid pointer access. An earlier control with a different
checked entry map admitted 50 functions; it is not the paired baseline here.

Raw output: `results/u-busybox-dead-code-20261003/{control,full}/`.
These are standalone synthetic-entry load probes, not live replacement.
Arena compatibility isolation does not constitute verifier admission.
