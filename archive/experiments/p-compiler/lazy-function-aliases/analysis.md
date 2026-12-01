# Callable aliases without eager whole-module extraction

## Question

Can an alias-bearing module retain lazy function extraction while preserving
selected unit bytes, source contracts and execution?

## Setup

MEASURE retained filesystem/isolation extractor SIGKILLs in its ladder report.
Their cause is unknown. Inspection of the existing `batch_units.cpp` found an
independent eager path: any function alias forced `materializeAll()` before
extraction so aliases could be replaced and erased from the source module.
This loaded unrelated bodies even for selected-root extraction.

The existing `References` value materializer now maps a callable alias's actual
aliasee through its existing `ValueToValueMapTy`. Direct and aliased references
share the same mapped declaration. Source aliases stay alive for the lazy
reader; no source-wide replacement needs unread bodies. Real referenced bodies
still materialize before contract analysis. Eager preparation and inventory
retain their previous alias canonicalization. Data aliases keep their existing
storage handling. There is no new extractor, worker limit, queue or runtime
instruction.

The extractor uses current shared source/headers and LLVM 18.1.3, captured by the
existing content-keyed builder and pinned in the workstream's one build directory.
The focused matrix compares eager/lazy/default units and manifests byte for
byte, including direct aliases, callback initializers, pointer results,
closures, source contracts, text input, assembly and per-CPU forms. A synthetic
alias-bearing bitcode module selects one root and leaves an unrelated arithmetic
body unused; existing peak-RSS diagnostics compare the same producer's modes.

The existing split-product KVM test adds an alias to its input module without
changing the native bit-count function bodies. It compares whole/split text,
independently compiled instruction forms, normal verifier checks and native C
results. It uses the modified LLVM 18.1.3 BPF backend and retained Linux 7.1.8+
#10 (October 30 14:56:54 UTC), host CPU and 1024 MiB. This prepared shared guest and
compiler are not a clean source cohort. Commands are in [config.json](config.json).

## Results

| Focused control | Result | Evidence |
|---|---|---|
| Eager/lazy/default selected units and contracts | Byte-identical; LLVM verification passes | `results/asm/lazy-alias-final-unit.log` |
| Callable alias address, pointer result, closure and text cases | Pass | Same unit log |
| Synthetic selected-root peak RSS | Eager: 69,716 KiB; lazy: 53,248 KiB, with identical output | Same unit log |
| Reconstructed split-product native comparison and normal BPF verification | Pass in real KVM | `results/asm/lazy-alias-kvm/bit-counts/` |
| Whole/split and independent assembly/static/per-CPU instruction comparisons | Pass; synthetic per-CPU address is not executed | Same KVM invocation's command logs |

[results.csv](results.csv) retains focused verdicts and memory observations.
These are compiler resource diagnostics, not coverage counts. The existing
measurement pipeline and its interrupted inputs were left intact.

## Limits

The memory comparison covers one selected-root synthetic input. A complete
extraction may eventually materialize every requested body; its peak and
interruption recovery remain unmeasured here. This does not establish that
aliases caused either reported SIGKILL or that the change prevents OOM.
No whole-rung population, configured image or coverage measurement was run.
Alias call/address resolution has byte-identity controls; KVM executes the
split bit-count bodies from an alias-bearing module, not every alias contract.
The existing normal verifier remains authoritative.

## Conclusion

Callable aliases no longer force unrelated source bodies into memory before
lazy extraction. Existing unit bytes and contracts remain unchanged in focused
controls, and the reconstructed split product passes real KVM comparison.
The pinned extractor can enter a future compiler snapshot without mutating
the active measurement producer.

After publication, the completed generated KVM work directory was retired to
reduce workspace use. The pinned extractor, backend, guest configuration and
kernel remain; the recorded test command recreates its work directory. All raw
results remain under `results/asm/`. The retirement receipt is
`results/asm/lazy-alias-workspace-retirement.json`. This changes no code or test
verdict and needs no additional compiler or guest execution.
