# Generic typed-store diagnostic

Kernel `094d11884` contains the generic checks and scoped L1 field authority.
Apply only `l1-execution-fixture.patch` to that pin for the current control;
the patch adds private input/test-run plumbing and is excluded from the product
gitlink. [Current messages, before/after RCU counterexample and differentials](../../archive/experiments/u-imports/typed-store-landing-20261010.md).
`fields-named` and the libbpf C binder resolve each writer from final function
records before loading. Required unsafe admissions exit 3 before writers run.
Compile the binder with the pinned `kernel/tools/include/uapi` headers.

The paragraphs below reproduce the preceding diagnostic, not today's product
patch or current command's numeric field format.

The current control uses `l1-nullable-destination-control.patch`, based on kernel
`070ca0e24`. **Diagnostic only; do not land:** the preceding source-derived subobject
arguments and constant field-index branches admit the real LRU writer, whose
64 snapshots match native Linux. A later load-only NULL-chain control also
admits an invalid write destination. The strict correction rejects that
destination, preserves nullable facts, and admits an explicit source check;
counterexamples are repaired directly.
The patch includes a private fixture program type/test runner that must never
become the component runtime.
[Current verdicts, differential extracts and identities](../../archive/experiments/u-imports/typed-store-nullable-destination-20261010.md).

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
  --image .build/u-nullable-store-kernel/arch/x86/boot/bzImage \
  --btf .build/u-nullable-store-kernel/vmlinux \
  --types-plugin .build/u-nullable-store-control/types.so \
  --build .build/u-nullable-store-control \
  --out results/u-nullable-store-20261010
```

Build `types.so` from `tools/componentizer/btf_type_pass.cpp` with LLVM shared
plugin flags and PIC libbpf `sharedobjs/libbpf-in.o`. The runner selects only
the requested real source controls, never a whole-image batch. `--prepare-only` starts no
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

`control matrix` includes `nullable-null-chain`: NULL is stored into
nullable `list_head.prev`, reloaded, then used as a pointer-write destination.
**Load only, never execute.** Admission exits 3, so the runner's guarded writer
execution stops. The corrected guest rejects it and executes only the separate
explicitly checked insertion expression. Canonical LRU/list, hlist and rbtree
remaining rejections/binding gaps are retained. Exact build,
source-preparation, guest commands and source snapshots are in the cited raw.
