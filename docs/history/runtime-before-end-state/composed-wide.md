# BusyBox composed route with wider arguments, 2026-10-03

The matching-image 1,021-function census remains **163 compiled / 52 stock-verifier admitted** in the saved Clang/LLVM 18.1.3 round: **+0 / +0** from this routing change. The earlier composed route loaded four of those 52. This run generates BTF-typed stubs for 47 and builds 43 real-argument objects. The strict 43-provider oracle loads **11** through the stock verifier and correctly fails its complete-admission gate. The separate 11-provider oracle passes. Ten loaded functions execute during the BusyBox command. The other five of the original 52 have no usable BTF function prototype or a by-value aggregate in this source image; four BTF-covered entries hit BPF backend assembly errors, and 32 built entries fail live-argument admission.

The generated stubs carry 64-bit integer values and a token in the existing L1 frame. A type-specific kfunc retrieves each pointer argument from the active native invocation, so the verifier sees a BTF pointer instead of a frame scalar. A full-width output kfunc handles 64-bit results; pointer-result kfuncs are generated with the matching BTF type. A missing required output or failed L1 dispatch falls back to native. The existing KOperation proofs are registered for non-sleepable component raw tracepoint programs as well as syscall probes; no verifier analysis, budget, or bytecode structure was changed. The compiler promoted local source definitions only to link the generated entry, then retained the original function bodies.

Native and substituted BusyBox output was identical: `EBPFOS` followed by `hello from the initramfs`. The passing 11-provider guest reported `first_divergence=-1`, 699 compiled calls, 43,534 ftrace entries in the substituted window, and zero trace overruns or dropped events. The image SHA-256 was `8026b097d8db17160d6febc119b04ed152310f6ea3f71283601cd33ce65f1179`. Raw strict audit and passing oracle are under `results/r-composed-wide-20261003/{all43-strict,admitted11}/`.

The current pinned kernel's changed route objects also compiled, and `make kvm-test` passed all 10 tests in a separate real four-vCPU KVM run: `results/kvm-test-20261003T193137Z/`.
The guest result now prints the number of providers with a positive call delta; a four-provider KVM control recorded `exercised=3` with the matching three nonzero provider rows in `results/r-composed-wide-20261003/exercised-counter/console.log`.

| Admitted function | Compiled calls | Native fallbacks |
| --- | ---: | ---: |
| `__accumulate_pelt_segments` | 36 | 0 |
| `__x64_sys_rseq` | 4 | 0 |
| `arch_cpu_idle_exit` | 127 | 0 |
| `d_op_flags` | 4 | 0 |
| `inode_just_drop` | 4 | 0 |
| `irq_fpu_usable` | 1 | 0 |
| `kernfs_active` | 20 | 0 |
| `ksoftirqd_should_run` | 2 | 0 |
| `rcu_is_cpu_rrupt_from_idle` | 462 | 0 |
| `rw_verify_area` | 39 | 7 |
| `sigaction_compat_abi` | 0 | 13 |

`rw_verify_area` proves live typed pointer arguments, with seven calls using native fallback when a required pointer was null. `__x64_sys_rseq` proves a signed 64-bit result. Pointer-result code compiles in the current pinned kernel and the KVM image, but neither BusyBox pointer-return candidate passed live verifier admission: `get_pid_task` has an invalid variable offset on a borrowed pointer and `exact_match` passes a scalar-or-null value where the typed result kfunc requires a BTF pointer. Several other candidates write directly through borrowed BTF pointers, which the stock verifier rejects with `only read is supported`. These are source/effect-contract blockers, so the route does not claim all 52 can run composed. Arena compat isolation in the earlier census is not verification of live native-pointer execution.
