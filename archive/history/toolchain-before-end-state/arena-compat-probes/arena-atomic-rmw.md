# Arena atomic read/modify/write feasibility

This isolated experiment asks whether a component program can apply atomic
increments and decrements to an arena word with the available BPF compilers,
and separately whether they can compile an atomic-only load. It changes no
kernel or product code.

Run with `sh archive/experiments/arena-atomic-rmw/run-kvm.sh .build/kernel-x86_64
results/arena-atomic-rmw-<name> clang-18` (or `clang-19`). The script records
compiler diagnostics, the exact kernel and binary hashes, and the complete
four-vCPU KVM console. A guest exit through `isa-debug-exit` returns QEMU
status 1 for success.

On 2026-10-01, both Ubuntu Clang 18.1.3 and 19.1.1 compiled the provider.
The guest's component program allocated one arena page, initialized its word
to 11, performed two `__sync_fetch_and_add(word, 1)` operations and one
`__sync_fetch_and_sub(word, 1)`, and read the final word. Both KVM runs
reported `first=11 second=12 after_add=13 old_sub=13 final=12` and
`ATOMIC_RMW_PASS`. The exact guest kernel reported
`7.1.8-00170-g000254318882-dirty`; the image, vmlinux, BPF object, and
runner hashes are in each result's `identity.txt`.

The separate `__atomic_load_n(..., __ATOMIC_RELAXED)` probe failed in both
compiler backends with `Cannot select: ... AtomicLoad`; its source and raw
compiler failures are kept with each result. That compiler failure does not
imply that an ordinary arena load or an atomic read/modify/write is rejected
by the verifier. The BPF object disassembly contains an `atomic_fetch_add`
instruction for the increment and decrement (with a negative operand for the
decrement).

Raw runs: `results/arena-atomic-rmw-clang18-final-20261001/` and
`results/arena-atomic-rmw-clang19-final-20261001/` (untracked). This is a
serial one-word feasibility check, not a concurrent refcount correctness
test, a Linux object takeover, or a general compiler fix. Arena isolation is
not verification.

## Zero-delta read variant

The same provider also has a fifth method that attempts to read the old word
with an atomic operation. Pass `dynamic` or `constant` as the script's fourth
argument. The script snapshots `bzImage` and vmlinux together before looking
up the kfunc ID because the shared build directory can change during a run.

With the 2026-10-01 kernel image identified in the following raw results,
Clang 19 turned the literal `__sync_fetch_and_add(word, 0)` into
`atomic_fetch_or(0)`. The verifier rejected it with `BPF_ATOMIC stores into
R2 arena is not allowed`. A zero delta supplied through the test-run context
produced `atomic_fetch_add` instead. The component loaded and returned 13
before decrement and 12 afterward, matching the ordinary reads without
changing the value. Clang 18 also passed the dynamic variant.

Raw runs: `results/arena-atomic-constantzero-final-clang19-20261001/`,
`results/arena-atomic-dynamiczero-final-clang19-20261001/`, and
`results/arena-atomic-dynamiczero-final-clang18-20261001/`. The two final Clang 19
runs use the same kernel image and vmlinux hashes. The failed literal-zero
variant is an observed instruction-selection and verifier interaction, not
evidence that all arena atomic reads are impossible. Fetch-add with zero has
read/modify/write semantics and stronger ordering than a relaxed atomic
load; this experiment does not establish it as a drop-in replacement for
Linux refcount reads or prove concurrent correctness.

## Four-thread contention check

Pass `stress` as the fourth script argument. Four guest threads start together
and each executes 100 test-run calls against the same component program and
arena word, using the runtime delta path with delta 1. Starting from 12, the
runner checks that the 400 returned old values contain every integer from 12
through 411 exactly once and that the final value is 412. The 4-vCPU KVM
runs with Clang 18 and 19 both reported zero duplicate/out-of-range values,
zero missing values, and `ATOMIC_CONCURRENCY_PASS`:

- `results/arena-atomic-stress-clang18-20261001/`
- `results/arena-atomic-stress-clang19-20261001/`

This catches lost updates in the tested run. `BPF_PROG_TEST_RUN` and guest
scheduling may serialize some calls, so this does not prove all possible
interleavings, memory ordering, or Linux refcount behavior.
