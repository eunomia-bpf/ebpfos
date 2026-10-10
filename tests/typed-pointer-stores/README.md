# Generic typed-store diagnostic

The current control uses `l1-modeled-lifetime-control.patch`, based on kernel
`39766d799e0f`. **Diagnostic only; do not land:** the required negatives pass
and loaded-pointer insertion executes, but the actual canonical LRU writer
still rejects a union-derived untrusted pointer. The patch includes a private
fixture program type/test runner that must never become the component runtime.
[Verdicts, differential extracts and identities](../../experiments/u-imports/typed-store-modeled-lifetime-20261010.md).

It follows the approved lifetime boundary: ordinary borrowed Linux objects use
preserved source synchronization, while references/RCU tracked by the verifier
retain their checks. It preserves read-side nullability/trust, forbids acquired
reference escape, and checks per-global field authority before write hooks.
The full negative matrix runs before any pointer writer executes. Source globals
have named BTF parameters and actual independent validation. LRU uses original
canonical IR; insertion is a raw global BPF expression and separate native Linux
source expression. The private fixture returns topology indices and all changed
fields, never addresses. No negative program is executed.

Apply exactly one archived patch; the old `l1-control.patch` admitted a wrong
NULL and `l1-read-facts-control.patch` overconstrained ordinary lifetime. Build
with LLVM 18, pahole 1.31, canonical configuration plus existing L1 options:

```sh
python3 -P tests/typed-pointer-stores/run.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-modeled-store-kernel/arch/x86/boot/bzImage \
  --btf .build/u-modeled-store-kernel/vmlinux \
  --types-plugin .build/u-modeled-store-control/types.so \
  --build .build/u-modeled-store-control \
  --out results/u-modeled-store-20261010
```

Build `types.so` from `tools/componentizer/btf_type_pass.cpp` with LLVM shared
plugin flags and PIC libbpf `sharedobjs/libbpf-in.o`. The runner selects only
three real functions, never a whole-image batch. `--prepare-only` starts no
guest; `--prepared` regenerates field tables against the final image BTF and
rebuilds the native driver so source initializer changes cannot retain a stale
oracle. Extract messages with `report.py RAW CSV`; missing prerequisites are
untested, not rejected. Analysis and small extracts must be pushed before raw
retirement. `--nullability-only` is the earlier scoped counterexample/retry mode.
