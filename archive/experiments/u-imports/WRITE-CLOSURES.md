# Scalar field-write closure pilots — 2026-10-07

[Design and soundness limits](../../docs/idioms/kernel-writes.md).

| Measured form | Compiled source functions | Admitted | Running |
| --- | ---: | ---: | ---: |
| LLVM internalized, debug linkage still global | 2 | 0 | 0 |
| Caller-context placement finalized in BTF | 2 | 2 | 2 |

`bprm_stack_limits` and `vm_stat_account` are extracted from the canonical
original linked IR, including their entire callee closure (both leaves).
The C++ pass records five scalar fields and keeps the actual stores. The
fixture entry creates private objects with source BTF layouts; it invokes the
unchanged source bodies as static subprograms. No native argument helper,
native import, substitution, ownership takeover or writeback is involved.

Two four-vCPU KVM guests run separately: BPF and the same source IR compiled
natively. All **1,024 cases** agree on returns, initialized/result fields and
zero bytes outside those fields. The successful program has **three JIT
subprograms**, 958 JIT bytes. Stock verification processes 21,746 instructions
under its unchanged 1,000,000 limit. Seven host diagnostics pass: exact scalar
field, and refusal of partial, spanning, dynamic, pointer, atomic and external
implementation forms. These are scoped checks, not universal proofs.

Source Linux 7.1.8/LLVM 18.1.3: `/workspaces/canonical/20261006-2d3e88d9f/`.
Test bed: post-removal kernel `29b9b93fd`, `CONFIG_NET=y` added for syscall
`test_run`. There is no native ABI/type-ID dependency; private fixture layouts
are checked against the source BTF. The test bed remains native Linux and
establishes no all-eBPF kernel boot. Shared-object authority, allocation,
ownership transfer, synchronization and switching are not proved.

Raw: `results/u-field-closures-20261007/` retains the first rejection;
`results/u-field-closures-20261007/final/` holds the final commands, source/
compiler/image identities, exact stock log, both serial logs and summary.
Large IR, generated fixture headers, binaries and image are in `.build/`.

```sh
python3 archive/experiments/u-imports/run-write-closures.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --results results/u-field-closures-20261007/final
python3 tools/componentizer/idioms/test_write_contract.py \
  --tool .build/u-field-closures/write-contract
```

This adds **two demonstrated caller-context closure pilots**. M2's last
published whole-configuration count is 2/21,462; adopting these additional pilots into
that headline is separate from this scoped execution result. No blanket
field-write handling or additional roots are credited.
