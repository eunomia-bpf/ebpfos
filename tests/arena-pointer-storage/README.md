# Stored pointer execution diagnostic

Compile the typed operation with clang 19 or newer, then run from the repository root:

```sh
mkdir -p /workspaces/prepared/arena-storage
clang-19 -target bpf -O2 -c tests/arena-pointer-storage/operation.bpf.c -o /workspaces/prepared/arena-storage/operation.o
llvm-objcopy --dump-section .text=/workspaces/prepared/arena-storage/operation.bin /workspaces/prepared/arena-storage/operation.o
```

Add the prepared input to the shared guest configuration:

```json
{"tests/arena-pointer-storage": ["--operation", "/workspaces/prepared/arena-storage/operation.bin"]}
```

Inside a queued guest job, run `make test JOBS=3
PYTEST_ARGS="--guest --kernel-image=<existing-bzImage> --guest-config=<cases.json> tests/arena-pointer-storage"`
(on one shell line). Use the memory-fitting worker count from docs/testing.md.


The binary must be named `operation.bin`; the guest loads its exact
instructions. The operation has no relocations or calls. The historical
record used a Clang 19 typed-source fixture because Clang 18 could not lower
its explicit arena address-space cast. Current execution consumes an already
prepared operation and the one existing kernel image; it creates no compiler
copy, kernel tree or extra build. The image must already provide CONFIG_NET,
CONFIG_BPF_SYSCALL and the arena support the probe exercises. If those inputs
are absent, the historical execution is unavailable under the no-rebuild
order; this README does not direct a configuration change.

The former instructions to copy a build and compile another kernel are kept
verbatim in [the historical README](../../archive/tests/arena-pointer-storage/README-before-single-entry.md).
They are not current reproduction steps. This is a mechanism diagnostic,
not the canonical application benchmark.

The explicit BPF instructions exercise the pinned upstream arena address-space contract, following `kernel/tools/testing/selftests/bpf/bpf_arena_common.h` and the verifier's `BPF_ADDR_SPACE_CAST` handling. The experiment compares ordinary array-map pointer loads, arena pointer loads without a cast, and arena pointer loads with the upstream address-space cast. The first two must reject the scalar dereference. The third explicit-instruction case and fourth clang-generated typed-source case must execute via `BPF_PROG_TEST_RUN`, produce nonzero upstream JIT bytes, return 42, and update the pointed-to arena word from 41 to 42.

This is a storage mechanism diagnostic, not production compiler output, application continuity, or proof of object identity/lifetime. Arena containment alone cannot justify applying a cast to an arbitrary loaded Linux pointer. Production lowering still needs LLVM-derived object authority and a consistent arena representation across pointer stores and loads.

The pytest case also accepts `--probe-source` and `--expected-marker` in its guest configuration for a prepared variant of the probe.
