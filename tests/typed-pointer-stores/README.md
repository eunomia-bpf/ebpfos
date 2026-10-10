# Generic typed-store diagnostic

The current control uses `l1-modeled-lifetime-control.patch`, based on kernel
`39766d799e0f`. **Diagnostic only; do not land:** source-derived subobject
arguments and constant field-index branches admit the real LRU writer, whose
64 snapshots match native Linux. A later load-only NULL-chain control also
admits an invalid write destination. The model is held for operator decision.
The patch includes a private fixture program type/test runner that must never
become the component runtime.
[Current verdicts, differential extracts and identities](../../experiments/u-imports/typed-store-source-views-20261010.md).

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

## Source views and decisive stop

`control views` checks a zero-offset `bpf_lru_node` to `list_head` subobject
argument against stock global-call BTF checks; wrong task/scalar arguments
reject. `prepare ... trusted-views ...` appends source-derived embedded
record views to a diagnostic physical prototype without changing addresses.
`prepare ... array-fields ...` branches a small fixed record-array access to
constant slots, retaining the original dynamic block as fallback. No bounds
are masked or invented; the stock verifier must prove fallback unreachable.
Both generic helpers stay under tests until the memory model is decided.

`control matrix` now includes `nullable-null-chain`: NULL is stored into
nullable `list_head.prev`, reloaded, then used as a pointer-write destination.
**Load only, never execute.** Admission exits 3, so the runner's guarded writer
execution stops. The final 2026-10-10 guest executes no pointer writer; the
previous LRU execution preceded discovery of this counterexample. Exact build,
source-preparation, guest commands and source snapshots are in the cited raw.
