# Component Compiler MVP

Dynamic loading is not the hard part. Linux already loads and verifies BPF ELF
objects, and an eBPFOS route can atomically publish a new provider. The hard
part is deciding whether the object being loaded is the object that was
reviewed, implements the same typed resource, preserves abstract state, stays
within delegated authority, and can replace the old provider without mixing
epochs.

The MVP keeps the normal implementation path and does not add another compiler
backend:

```text
restricted C (Rust contract form is reserved)
  -> pinned Clang -> ordinary LLVM IR
  -> LLVM's existing BPF backend -> BPF ELF + BTF

candidate contract + out-of-band trusted policy hash
  -> contract, origin, authority, and schema checks
  -> controlled build and final ELF/BTF audit
  -> atomic publication of .o + header + manifest + load-check metadata
```

`component-gen` does not attempt to compile arbitrary Linux C unchanged. The
contract supplies information that C and LLVM IR do not contain: stable
resource and method identities, the abstract-state schema, each provider's
concrete-state schema and map tuple, migration operations, capability/effect
requirements, and verifier resource budgets. The JSON schema also reserves the
normal Rust-to-LLVM path, but this first admission policy intentionally proves
only the real C V1/V2 providers; an unconfigured Rust provider fails closed.

## Trust and admission boundary

The candidate contract is not allowed to define its own security semantics.
[`file-provider-admission.json`](../contracts/policy/file-provider-admission.json)
is the repository fixture for an independently reviewed policy. At deployment,
the operator or loader must supply its expected SHA-256 out of band. Editing
the policy, capability meanings, source origins, toolchain, or provider
declarations changes that digest and is rejected until the trust anchor is
explicitly updated.

The trusted policy fixes:

- stable capability IDs, their effect meanings, and the delegated ceiling;
- required independent header origins, typed roles, and their file digests;
- the exact V1/V2 source dependency closures and compiler/bpftool binaries;
- program section and symbol, map symbol/type/tuple, helper inventory,
  conservative derived effects, BTF context layout, and instruction budget;
- the expected byte-for-byte final BPF ELF SHA-256 for each provider;
- every full semantic schema SHA-256 to legacy runtime u64 mapping.

Origin `role` strings are policy-protected provenance labels. Admission does
not grant semantics merely because a label sounds trusted: the executable
binding is the exact group/path/SHA, typed contract field, and independently
compiled header check.

This tool currently produces a **host admission package**, not completed kernel
enrollment. The current runtime does not yet consume and enforce this package,
so directly loading a hand-written ELF can bypass the host tool. The generated
metadata therefore says `runtime_enrollment_complete: false`. The kernel
enrollment path must independently canonicalize and hash the trusted policy,
take `expected_elf_sha256` from that policy rather than trusting a package's
self-reported digest, rehash the ELF, run the BPF verifier, enforce the remaining
runtime budgets, and atomically bind component ID, contract hash, policy hash,
ELF digest, and the loaded program identity. Until that path lands, the package
is evidence for tests and the next loader stage, not a claim that arbitrary
runtime loads are secured.

The schema registry is checked as a bijection: one full schema SHA cannot name
multiple runtime IDs, and one runtime ID cannot name different full schemas.
This preserves the current UAPI labels without treating those 64-bit values as
self-authenticating schema identities. Loader and migration metadata always
carry the full SHA.

Admission is mandatory for `validate`, `check-source`, and `generate`:

1. The contract and policy pass their structural and cross-field validators.
2. The supplied policy digest and every pinned origin digest are verified. All
   origins are then copied into one private build snapshot and rehashed; every
   later source check and provider build reads only that snapshot. Both the
   component headers and Linux UAPI group are required, so an equal-valued but
   semantically unrelated constant cannot replace a typed map tuple binding.
3. Each generated-header ABI translation unit is compiled with `-nostdinc` and
   `-MD`; its complete dependency closure must be exactly the policy-pinned
   snapshot headers plus hash-pinned, exclusively materialized forwarding
   shims. Provider C is also compiled with `-nostdinc`, and its exact pinned
   dependency closure must match policy.
4. Pinned Clang produces textual LLVM IR from the snapshot. Inline or module
   assembly is rejected in this compiler-produced IR, including assembly
   introduced through macros or headers. Debug compilation paths are normalized
   so the policy-pinned ELF digest is independent of the checkout directory.
5. The same inspected LLVM module is compiled through LLVM's existing BPF
   backend. No externally linked object or native blob is accepted.
6. A stdlib ELF parser and pinned `bpftool` BTF dump verify EM_BPF/ET_REL,
   executable-section inventory, exact global function and map symbols,
   R_BPF_64_64 map relocation, helper/kfunc/subprogram calls, BTF map tuple,
   BTF call-context layout, and instruction count. The measured whole-object
   SHA-256 must then equal the policy-pinned expected ELF digest. Effects in the
   output are the policy's conservative interpretation of this measured
   inventory, not a candidate-only declaration.
7. The final object SHA-256 is embedded in the generated header, manifest, and
   load-check metadata alongside the complete trusted authority semantics.

Only static ELF instruction slots, exact map count, logical map-tuple bytes,
and absence of tail-call helpers are host-measured here. Static slots are not
the kernel verifier's processed-instruction complexity. Stack, loop, and
complexity acceptance still require the kernel BPF verifier/enrollment policy,
while call-byte limits require the component dispatcher. The output labels
these separately; declared budgets are never reported as measurements.

Generation happens in a private sibling staging directory. Only after all
checks and both generated C ABI translation units succeed is the complete
directory atomically renamed into place. A compiler, policy, origin, or ELF
failure reported by the tool leaves no partial admission artifact. Existing
paths, including symlinks, are never followed or overwritten. An uncatchable
process or machine crash can leave a hidden `.stage-*` directory, but it never
appears at the requested admission path and is not a valid package.

## Current real contract

[`file-provider.json`](../contracts/file-provider.json) describes the real V1
and V2 file providers. It independently checks the call context, all field
offsets, operation/flag values, V1/V2 runtime schema IDs, and both ARRAY map
tuples against the component headers and kernel UAPI. The gate then compiles
those two actual C translation units into two BPF ELF objects and audits the
objects described above; checked-in or self-reported ELF metadata is not used
as the positive result.

Assembly is not a second component format. The contract format can describe a
bounded, pure-scalar, effect-free leaf bound by a semantic hash, but it can
never carry code, a path, raw bytes, pointers, handles, or persistent state.
ReverseSim/NativeBPF can later supply a semantic model, proof artifact, lowered
code hash, and architecture binding. This MVP has no such proof verifier, so
every assembly leaf remains inadmissible even when its declaration is
structurally valid.

Run the complete gate with:

```sh
tests/component-gen/check.sh
```

The gate performs Draft 2020-12 schema validation, real V1/V2 builds and ELF
audits, two complete byte-for-byte deterministic generations (including the
`.o` files), generated-header compilation against both origins, and all
coordinated negative mutants. It requires `jsonschema`, the policy-pinned
Clang, and the policy-pinned `bpftool`.

This compiler boundary is one stage of the terminal architecture in
[`zero-c-architecture.md`](zero-c-architecture.md). eBPF is the canonical
portable component representation because its verifier, loader, maps, JIT, and
Linux bootstrap path make gradual migration executable now. It does not by
itself prove refinement, authority non-amplification, or epoch safety; those
obligations remain explicit inputs to the zero-native-C end state.
