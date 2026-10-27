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

Run `make kvm-test KERNEL_IMAGE=<bzImage> GUEST_CONFIG=<cases.json>`.


The binary must be named `operation.bin`; the guest loads its exact instructions. The operation has no relocations or calls. Clang 18 cannot lower the explicit LLVM arena address-space cast. The recorded run uses isolated clang 19 packages from the signed apt.llvm.org noble-19 repository, extracted under `.build/llvm19`, with its library directory in `LD_LIBRARY_PATH`; system clang and existing artifacts are preserved. The kernel must enable `CONFIG_NET=y`, which upstream requires for `BPF_PROG_TEST_RUN`, as well as the existing compiler configuration. Preserve the original compiler image: copy its build directory to a separate output, run `kernel/scripts/config --file <output>/.config -e NET`, then `make -C kernel O=<absolute-output> olddefconfig` and `make -C kernel O=<absolute-output> -j8 bzImage`. This uses the pinned upstream verifier/JIT, real KVM and four vCPUs; it is not the canonical workload gate.

The explicit BPF instructions exercise the pinned upstream arena address-space contract, following `kernel/tools/testing/selftests/bpf/bpf_arena_common.h` and the verifier's `BPF_ADDR_SPACE_CAST` handling. The experiment compares ordinary array-map pointer loads, arena pointer loads without a cast, and arena pointer loads with the upstream address-space cast. The first two must reject the scalar dereference. The third explicit-instruction case and fourth clang-generated typed-source case must execute via `BPF_PROG_TEST_RUN`, produce nonzero upstream JIT bytes, return 42, and update the pointed-to arena word from 41 to 42.

This is a storage mechanism diagnostic, not production compiler output, application continuity, or proof of object identity/lifetime. Arena containment alone cannot justify applying a cast to an arbitrary loaded Linux pointer. Production lowering still needs LLVM-derived object authority and a consistent arena representation across pointer stores and loads.

The pytest case also accepts `--probe-source` and `--expected-marker` in its guest configuration for a prepared variant of the probe.
