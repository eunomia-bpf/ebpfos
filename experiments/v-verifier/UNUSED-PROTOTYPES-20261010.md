# Unused pointer prototypes

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Apply the existing unused-pointer zero-word ABI at every arity; retain BTF type tags in the logical source signature | Focused independent admission of `__probestub_percpu_free_percpu` and `__probestub_percpu_alloc_percpu`; **WK full-run delta pending** | 4,096 separate native/eBPF KVM pairs, zero differences across six output words; 512 distinct returns; three globals independently safe; 40 processed instructions |

WK `001808` has 108 reference-size failures (92 unknown pointees, 16 function
prototypes). The two selected tracepoint bodies are empty; their source inputs
remain unobserved. Baseline objects reject with `UNKNOWN` reference size,
errno 22. Final objects load and their named independent bodies pass with
9 and 33 processed instructions. The initial rule left the tagged input
unchanged and admitted neither; the final rule transports no address or
capability for an unused value. No CPU-instance resolution is involved.

The logical source prototype and type tags still govern linking. Actual
operand-producing calls and their effects remain; the C control builds its
ignored inputs through a compiled producer export. All 4,096 shared-state
outputs also match the explicit producer/consumer order. Observed tagged
pointers, declaration contracts, unknown annotations and escaped callables
remain excluded. Host checks cover six positive/seven negative shapes,
extracted declarations, changed bodies, native preservation and repeat runs;
the existing address and scalar-packet suites also pass.

LLVM 18.1.3; BPF KVM uses stock-verifier image #108 (`48cdc9785170`). Native
Linux boots separately from the canonical `20261006-2d3e88d9f/image.bzImage`.
Canonical IR/BTF/images are referenced in place. This is a focused compiler
check and a generic ABI differential; WK alone runs the whole image.

Raw: `results/v-unused-prototype-20261010/`, retained compressed as
[v-unused-prototype-20261010.tar.gz](../../results/v-unused-prototype-20261010.tar.gz).
[Key CSV](UNUSED-PROTOTYPES-20261010.csv) includes final verdicts and the
excluded selection, metadata assertion, native-attribute and transport
diagnostics. The archive retains commands, exact objects and KVM logs.
