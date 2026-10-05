# Atomic effect registration for raw components

The current pinned 1,031-function BusyBox cohort has 13 BPF compiler
candidates and six stock-verifier loads. Its recorded load table reports two
atomic effect calls rejected because the raw tracepoint hook did not register
them: `recalc_sigpending` (`atomic_or8`) and `set_personality_64bit`
(`atomic_and8`). Composed execution has not been measured.

Kernel commit `9d339108f` registers the existing byte and word atomic effect
kfuncs for component raw tracepoint programs using the standard kfunc ID set.
The non-atomic, non-sleeping effect set stays on the syscall hook. The same
component-only filter applies to both hooks; the byte compare-exchange set
gets the same raw registration. No verifier rule or budget changes.

The reused U kernel build linked successfully. A four-vCPU KVM guest loaded
the **same 13 recorded BPF objects** using
[`raw_component_load.c`](raw_component_load.c), which selects the component
flag for raw tracepoints and adds `BPF_F_SLEEPABLE` only for other program
types. Six loaded, seven failed. The two targeted first failures moved from
"calling kernel function ... is not allowed" to "args#0 pointer type UNKNOWN
is not supported". Both pass permission lookup and fail the stock verifier's
typed-pointer check. The measured counts are **13 → 13 compiled, 6 → 6
admitted, composed unmeasured → unmeasured**. The remaining failures are one
missing extern BTF and four read-only field accesses. This guest uses the
current development kernel and is a focused admission comparison, not a
matching-image BusyBox composition result.

Raw evidence: `results/m2-unified-typed-measurement-20261005/stock-loads.tsv`
(before); `results/u-atomic-raw-20261005/kernel-build.log`,
`guest-typed-flags.log`, `qemu-typed-flags-exit-code.txt`,
`kernel-image.sha256`, and the saved diagnostic loader source (after).
An initial guest run with the prior M2 loader reached the current kernel's
program-flag check with raw tracepoints marked sleepable and returned `EINVAL`
before verifier logging; `guest.log` records that harness failure.

The next admission step is a generated, BTF-typed field accessor with M3
ownership rights for these object fields. Passing a `void *` into the atomic
effect cannot preserve the task pointer's BTF type, and a cast would not
provide the required ownership check.
