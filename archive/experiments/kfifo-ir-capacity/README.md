Archived from archive/experiments/kfifo-ir-capacity; canonical location: archive/experiments/kfifo-ir-capacity.
The original entry and historical links remain compatibility aliases.

# Historical kfifo extent experiments

[Original report](../../history/toolchain-before-end-state/kfifo-lifecycle/IR-CAPACITY.md)
is archived unchanged. Its commands are historical, not current recipes.

The Python-generated migration route and its generator-only runner are removed. Remaining source/IR extent diagnostics are not end-state closure admissions; their historical measurements do not establish general pointer authority or safe switching.

Current migration code production is the C++ LLVM/libbpf
[version pass](../../../tools/componentizer/migrate/README.md).
The [runtime reference model](../../../runtime) keeps epoch, migration and
rollback diagnostics. End-state proof still requires a complete compiled
closure, stock admission and KVM differential execution.

## Retained host extent diagnostic

`extract.cpp` reads LLVM IR and reports the declared byte/element bound of
one initializer call and its constant map-value offset. It changes no code
and establishes neither buffer ownership nor verifier admission. Build and
inspect the independent manual fixture with current LLVM18:

```sh
mkdir -p .build/u-endstate-compiler/extent-removal
clang++ -O2 archive/experiments/kfifo-ir-capacity/extract.cpp \
  $(llvm-config --cxxflags --ldflags --libs core irreader analysis support --system-libs) \
  -std=c++17 -o .build/u-endstate-compiler/extent-removal/extract
clang -target bpf -O2 -emit-llvm -c \
  archive/experiments/kfifo-ir-capacity/dynamic_probe.bpf.c \
  -o .build/u-endstate-compiler/extent-removal/dynamic.bc
.build/u-endstate-compiler/extent-removal/extract \
  .build/u-endstate-compiler/extent-removal/dynamic.bc \
  kfifo_dynamic __kfifo_init state 20
```

The bounded fixture reports 32 bytes and two-byte elements. Unbounded input,
a wrong offset and a missing initializer are refused. Generated bind/commit
branches and every generator-dependent recipe have been removed, including
the stopped workstream's variable-element KVM recipe. The independent manual
variable-element probe and explicit-loader driver remain diagnostic fixtures;
they provide no native route or generated binding. Their map-state descriptor
model is not an end-state shared-object ownership or switching proof.
See the [inventory](../../history/2026-10-06-transitional-removal.md).
