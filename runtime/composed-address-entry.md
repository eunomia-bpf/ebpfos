# Address-only pointer arguments in composed calls

`entry.py --address-plugin PATH` uses LLVM use analysis to identify pointer
arguments whose address is examined without accessing memory through them.
The analysis follows GEPs, comparisons, integer conversions and arithmetic.
It rejects dereferences, pointer returns, stores, escaping calls and address
bits converted back into pointers. It changes no source instruction.

The generated entry passes these arguments' original frame bits, including
null, to the unchanged source signature. Other live pointers retain their
BTF-typed accessors and native fallback. This is address transport, not a
cast granting memory access: the stock verifier sees scalar address arithmetic
and continues to check every memory operation.

## Measured result

The latest accumulated canonical cut remains **892/1,031 compiled / 221
actual admitted**, including 115 source-bearing and 106 probe-only programs.
One empty loader success is excluded. Inputs:
`/workspaces/canonical/20261004-f696333e3/selected892-audited/`.
Source presence after specialization does not prove the native argument ABI.
This round cites the existing census; it did not reload all 892 objects.

The new rule applies to the real `copy_from_kernel_nofault_allowed` source
unit (2541). Control and candidate use the same normal-cut source, measured
boot features, section/machine/P lowering and BTF-generated native stub.
The control's typed accessor produces a verifier `scalar_or_null`; address
arithmetic is rejected. The candidate needs no pointer accessor and passes.

All guests used real KVM, four vCPUs and 3 GiB RAM:

| Run | Selected | Composed | Exercised | Compiled calls | Native fallbacks | Output equal | Exit |
| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| Matched control | 28 | 27 | 24 | 1,003 | 0 | yes | 1 |
| All available route objects | 144 | 28 | 26 | 1,183 | 0 | yes | 1 |
| Final admitted package | 28 | 28 | 25 | 739 | 0 | yes | 0 |

The first two exits report incomplete package admission. The final package
contains every admitted real-argument object from the diagnostic. It has
zero native-import calls, no trace drops/overruns and `first_divergence=-1`.
The new provider made **eight compiled calls**, with zero fallback calls.
The 28 per-provider rows sum to 739; raw `final/calls.tsv` records each count.
Counts vary with scheduling; this is a bounded BusyBox differential.

This rule moves **892 -> 892 compiled / 221 -> 221 admitted / 27 -> 28
composed (+1)**. BTF represents 220/221 admitted names; `slab_alloc_node`
lacks a FUNC. Only 144 real-argument objects are available, and 116 still
fail route admission. Standalone synthetic admission is not composition.

The reused route image contains generated L1 glue and differs from the native
census image. Its SHA-256 is
`4deace9532802c24f6fc0db28c1673fee41321db42b2554cbe4e46254d6e2473`.
Compiler: Clang/LLVM 18.1.3; pinned Linux source: `f696333e3`.
No kernel rebuild, submodule change, verifier change or budget increase was
made. Arena isolation is not verification. Existing staged outputs remain
transitional: U `63f6f534` supplies field candidates without per-component
write authority at program load, so direct owned-field writes await that
binding. The address-only provider has no state writes to roll back.

## API and handoff

Build the analysis plugin using the existing LLVM toolchain:

```sh
clang++ -fPIC -shared tools/componentizer/function_route/address_arguments.cpp \
  -o .build/r-f696-route/address-entry/address.so \
  $(llvm-config --cxxflags --ldflags --libs core passes) -Wl,-z,defs
```

Add `--address-plugin .build/r-f696-route/address-entry/address.so` to the
normal real-argument entry command. Analysis runs after source lowering and
saves `address-arguments.json`; no source rewrite or bytecode edit occurs.
For this round, the unchanged source unit and section/P plugins remain in
`.build/r-f696-route/section-entry/`. The candidate and matched control are
under `.build/r-f696-route/address-entry/{candidate,control}/`.

M2/S can use `.build/r-f696-route/address-entry/objects-144/` for the next
diagnostic, or `results/r-address-entry-20261005/selection/admitted-objects/`
for the final package. Pass that directory and the reused route image to
`experiments/m2-busybox-set/run-composed-kvm.sh`.

Raw evidence: `results/r-address-entry-20261005/`, with `control/`,
`all-available/`, `final/`, object hashes, analysis output and test logs.
`test_address_arguments.py` rejects dereference/escape/reconstitution cases,
emits BPF and matches direct native calls with generated frame transport on
2,084 inputs, including null and high address bits. Existing entry tests
pass 25/25. Discarded compiler-gap diagnostic intermediates were deleted;
large IR remains under the reused build, not results.
