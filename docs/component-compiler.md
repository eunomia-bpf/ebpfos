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

## Successor source and BPF compiler selection

For `selfhost-successor-load-image`, `--clang` remains the compiler for the
kernel-context source adapter. `--clang-bpf` independently selects the BPF
backend and defaults to `--clang`. The Makefile exposes
`SELFHOST_SUCCESSOR_BPF_CLANG`, defaulting to `/usr/bin/clang`.

The source-side LLVM toolchain serializes resolved IR to bitcode before BPF
code generation. This lets LLVM's own bitcode reader upgrade older constructs,
including constant-expression comparisons on PHI edges that clang 19 no longer
accepts in textual IR. It does not grant arena pointer authority or change the
kernel BTF identity. Both compiler executable hashes are recorded in the image
manifest; reused bytecode must retain its actual BPF compiler identity.

## Per-CPU pointer storage

Authenticated GS reads of directly rooted, aligned pointer-valued per-CPU
objects are lowered in the LLVM pass to actual pointer loads. The sidecar binds
the source global, section, extent and alignment to the selected CPU instance.
Integer consumers retain the loaded bits through `ptrtoint`; scalar-valued,
under-aligned and unresolved source operands keep their existing lowering.
Python authenticates this storage record and packages its relocation.

Storage identity does not grant authority over the loaded pointee. The record
explicitly marks pointer-value authority as unproved, so the upstream verifier
still rejects an unproved dereference. No initializer is substituted for a live
load, and no arena cast or pointer-lifetime claim is introduced.

The CPU root is a separate LLVM global bound to existing storage at packaging.
The current post-transform pipeline performs inlining/verification and disables
LLVM optimization at BPF code generation. Broader alias-based optimization
requires expressing the root's alias relationship with original accesses to
that CPU storage first.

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
enrollment path must verify the fixed policy and descriptor signatures against
its dedicated trust root, recompute their domain-separated record/content
digests, measure the normalized BPF load image and initial map inside the
kernel, run the BPF verifier, enforce the remaining runtime budgets, and
atomically bind those measurements to the exact program and map. Whole-ELF
SHA-256 remains a signed host provenance assertion because the kernel never
parses the ELF container. Until that path lands, the package is evidence for
tests and the next loader stage, not a claim that arbitrary runtime loads are
secured.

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

## Step 3 fixed-record package foundation

The original `generate` command remains the five-file host-admission boundary.
The additional `package` command consumes that same mandatory real build and a
second, independently pinned runtime policy. It emits the fixed records and
canonical state images needed by kernel enrollment without performing any
private-key operation:

- [`file-provider-runtime-production.json`](../contracts/policy/file-provider-runtime-production.json)
  contains only production V1/V2.
- [`file-provider-runtime-fault-test.json`](../contracts/policy/file-provider-runtime-fault-test.json)
  contains only the E2/E3/E4 recovery experiment under another realm/root.

```text
package.manifest.json
package.load-check.json
signing-request.json
ebpfos-admission-v1.h
metadata/{component-contract,compiler-policy,runtime-policy}.json
objects/sha256-<whole-ELF>.bpf.o
maps/sha256-<initial-state>.array.img
policies/g<generation>.{record,signing-payload}.bin
descriptors/<transition>.{descriptor,signing-payload}.bin
adapters/split-v1-to-v2.{record,signing-payload}.bin  # fault-test only
```

The policy record is exactly 256 bytes and the component descriptor exactly
1024 bytes, with little-endian integers and zero reserved bytes. The generated
C header asserts every field offset against the Python packer. Policy payloads
are exactly `"eBPFOS-policy-v1\0" || record`; descriptor payloads are exactly
`"eBPFOS-admission-v1\0" || descriptor`. The policy record digest hashes its
signing payload. The deterministic predecessor identity instead hashes
`"eBPFOS-content-v1\0" || descriptor`, so PKCS#7 encoding, file descriptors,
and kernel-minted grant IDs cannot perturb the offline DAG. The 64-bit
component ID is zero-extended into the 16-byte field in little-endian order.
`kernel_abi_sha256` hashes one canonical view containing both the typed file
call ABI and the complete fixed admission-wire sizes, offsets, magics, domain
prefixes, flags, and enums. The Linux-UAPI source-check independently compiles
all fixed wire layouts and their numeric constants from the hash-pinned v10
header, so the Python packer, generated C view, and kernel UAPI cannot drift as
unrelated declarations.

The signed numeric registries are fixed for this file profile. Domain and
verifier-profile ID 1 occupy mask bit 1. Capability bits 0--2 are
`file.read`, `file.append`, and `file.migrate`; effect bits 0--5 are
`map.lookup`, `map.update`, `object.read`, `object.write`, `state.read`, and
`state.write`. The runtime policy repeats each capability's effect semantics
and component-gen requires exact equality with the externally pinned compiler
policy. Descriptors must equal the ELF-derived effect inventory and be subsets
of the fixed policy ceilings. The production DAG is native -> V1 -> V2. The
fault-test DAG is native -> E2 under generation 1, then the exact signed bridge
E2 -> E3 -> E4 under generation 2. Cycles, future predecessors, missing
generations, duplicate transitions, or authority changes fail before output.

The fault-test package also carries one `split-v1-to-v2` state-adapter record.
It resolves the exact signed `split-reader` and `split-writer` descriptor
content digests after those records are built, binds source runtime schema
`0xeee4a07cb179aee4` to distinct target schema `0x303244deb5c78866`, and binds
fresh reader/writer role digests for transition 514.  The adapter itself has
only capability bit 2 (`file.migrate`) and the exact effect mask implied by
that capability.  Its one-operation `bounded-copy-v1` program copies at most
33,554,432 visible bytes without changing their abstraction; the program,
target-role records, complete adapter record, and detached-signature payload
use separate SHA-256 domains.  A bad program digest, wrong target schema, or
authority-amplifying target mask is rejected during policy validation, before
the compiler can materialize a map image or publish an output directory.

The record is exactly 640 bytes and its signing payload is exactly
`"eBPFOS-state-adapter-v1\0" || record`.  The package loader snapshots both,
duplicates the exact fresh source admission FDs, and asks the kernel to verify
the detached CMS signature, active policy identity, source role/schema/content
identities, target role digests, bounded program digest, and exact migrate
authority.  Successful sealing returns an immutable adapter FD; `INFO` reports
its signed record, content identity, and whether its policy generation is
still active.  The KVM gate rejects wrong program-digest, target-schema, and
target-capability mutants before either source map or admission state changes.

Sealing is deliberately not execution.  No route or epoch changes, and this
slice does not yet allocate target maps, run the bounded-copy program, or feed
the adapter FD into checkpoint restore.  The next obligation is a reversible
private conversion whose eventual graph publication is the sole
linearization point.

The signed runtime packages use the exact table below, not nonzero/range
placeholders.  The kernel hard-codes each use's profile, provider type,
transition, runtime/full schema, component, ABI, capability, effect, and
executable tuple.  It validates generation separately against the current
signed policy and validates the predecessor's generation, policy digest, and
content digest at claim and publication; generation is deliberately not an
absolute per-use kernel constant, so a later signed production generation can
bridge the same typed provider.  All five rows carry component ID
`0x46494c4500000001` zero-extended to 16 bytes, component version 1, ABI ID
`0x46494c4541424901`, ABI version 1, context and exclusive `max_ctx_offset`
1152, capability mask `0x7`, and effect mask `0x3f`. The executable tuple is
program type 31 with semantic flags `0x110`.

| Wire use | Profile | Generation | Provider type | Transition | Runtime schema | Predecessor |
| --- | --- | ---: | ---: | ---: | --- | --- |
| 1, production V1 | production | 1 | 1 | 1 | `0xc63b53e891db458e` | native |
| 2, production V2 | production | 1 | 2 | 2 | `0xeee4a07cb179aee4` | use 1 |
| 3, recovery E2 | fault-test | 1 | 2 | `0x101` | `0xeee4a07cb179aee4` | native |
| 4, recovery E3 | fault-test | 2 | 3 | `0x102` | `0xeee4a07cb179aee4` | use 3 |
| 5, recovery E4 | fault-test | 2 | 2 | `0x103` | `0xeee4a07cb179aee4` | use 4 |

Every fault-test row also carries the descriptor `TEST_ONLY` bit; no
production row may carry it. E3 intentionally keeps V2's full concrete-state
schema while using a distinct provider type and executable digest: its fault
wrapper changes the test executable, not the state layout. The full V1 schema
SHA-256 is `e20817b49ed142373257ef9b90e4141c292354237243a4a3737d41bbb5151474`;
V2, E2, E3, and E4 use
`4de66179de968df82e67828230135238eb0c0b72c3a80ea7fe726659a03cf41c`.

Executable identity is not the whole-ELF provenance hash. Component-gen takes
the exact audited program section and sole `R_BPF_64_64` map relocation,
changes the first `ldimm64` register byte from `0x01` to `0x11`
(`dst=r1, src=BPF_PSEUDO_MAP_FD`), and clears both 32-bit immediates. SHA-256 of
all resulting instruction bytes is the kernel-parity load-image digest. The
frozen V1 and V2 goldens are respectively
`33cd829c6aebfbc08f49e644e719ac7846288af47d2e0afb2b019ad980dcad8e`
and
`35519e526934c08088007184cd4f2e1566ec6c9bb3d0c4868faf35900de53837`.

Map initialization is also a generated artifact, not an unsigned loader
convention. `array-value-slots-v1` means the raw padded ARRAY element slots in
ascending key order, with an explicit zero default and bounded non-overlapping
writes. Production V1 and V2 are all-zero. Test E2 and E4 share the all-zero V2
image. E3 alone writes the three little-endian forensic configuration words
(magic, version 1, foreground-write ordinal 1) at key 32769 and leaves every
other byte zero. The full raw images are emitted, hash-addressed, and deduplicated.
Their canonical digests are V1
`661f7181a036c1076b491525eca3d006c9941939fa1db2eae873bce49a990a92`,
zero V2
`cb92f7c7ab39eea8b98311f2e5c4424fa107989f00b2ff600b908bede0f4b9e1`,
and E3
`4826c8ff2f14242f0068ec616b34f7825b47a7c51fff43f746349f128bbf37ef`.

Production and fault-test runtime policies use different realm IDs, signer
classes, root-bundle IDs, policy histories, package directories, and exact
descriptor-use inventories. A production policy cannot mention the E3 source,
artifact, use, or forensic initializer. E2/E4 use the exact component-gen V2
object; E3 is compiled through the same pinned LLVM/BPF and ELF/BTF audit path
from its separately hash-pinned wrapper. No `.key`, certificate, or `.p7s`
file is generated. `signing-request.json` only names the exact payload and the
future bounded detached-signature path for an external packaging stage.

The loader-facing sequence is intentionally narrow: select exactly one realm
package and trusted root; verify package hashes and detached signatures; read
the named ELF once into a private immutable buffer; create the exact ARRAY;
stream every byte of the named image; freeze the map; relocate and load the
named program; then pass only the fixed descriptor, detached signature, exact
program, and exact map to kernel SEAL. `max_ctx_offset` is the signed exclusive
context bound (1152 for this ABI); the verifier must independently measure a
subset. The manifests continue to state `signing_complete: false`,
`package_admissible: false`, and `runtime_enrollment_complete: false` until an
external signer and the kernel one-shot grant path complete those steps.

Example (the two expected hashes are literal out-of-band pins, never derived
from the candidate files inside a production invocation):

```sh
python3 tools/component-gen/component_gen.py package \
  contracts/file-provider.json \
  --policy contracts/policy/file-provider-admission.json \
  --expected-policy-hash "$compiler_policy_pin" \
  --runtime-policy contracts/policy/file-provider-runtime-production.json \
  --expected-runtime-policy-hash "$runtime_policy_pin" \
  --source-root "$repo" \
  --output-dir "$new_private_package_dir"
```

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

## Live per-CPU pointer storage

The LLVM transform recognizes authenticated GS pointer reads in both immediate
and typed memory-operand forms, and pointer stores whose value comes directly
from LLVM `ptrtoint`. It preserves the original pointer, volatility, alignment
and selected CPU storage slot. Unknown scalar stores retain their previous
handling. Loads and stores share the same source-derived eight-byte root;
this contract proves storage identity, not the loaded pointee's authority.
Memory-effect summaries on changed functions and their direct callers are
invalidated. The existing inlining/verification-only pipeline remains required
until all aliases of runtime-specialized storage are represented.

`tests/percpu-pointer-storage/generate.py OUTPUT_DIR` uses the production
transform and configured source descriptors to compile the two-value exchange
fixture. It uses the retained component graph and isolated Clang 19 build.
Pass its `operation.bin` through the existing `tests/arena-pointer-storage/run.sh`
with `PROBE_SOURCE=tests/percpu-pointer-storage/guest.c` and
`EXPECTED_MARKER=LLVM_PERCPU_POINTER_STORAGE_EXECUTION_PASS`.
The raw four-vCPU result in
`results/llvm-percpu-pointer-execution-20260908-v68b/` verifies actual stores and
loads, distinct live values and unchanged neighboring bytes. It does not
execute BusyBox or establish permission to dereference the loaded pointers.

## Preserve exact memory-copy operations

For authenticated, nonvolatile AS0 copies of 8–512 bytes with sufficient
alignment and dereferenceability, the LLVM pass restores the canonical
`llvm.memcpy` intrinsic. It retargets the existing call, preserving operands,
parameter attributes and metadata. This keeps the copy relation available to
subsequent analysis instead of replacing it with volatile integer accesses.
The upstream BPF backend selects the emitted memory instructions.

The sidecar uses `llvm-exact-aligned-copy-intrinsic` and records zero
pass-emitted loads/stores, widths and alignments. Validators also accept the
previous expanded-copy format, but reject hybrids. Neither format grants
identity, lifetime or authority to a pointer loaded from a copied object.

The existing execution fixture accepts an optional copy source:
`python3 tests/percpu-pointer-storage/generate.py OUTPUT_DIR tests/percpu-pointer-storage/copy-operation.ll`.
It copies two live pointers through stack storage and dereferences the copied
values under the upstream verifier/JIT. The real four-vCPU diagnostic and
actual object disassembly are retained in
`results/llvm-pointer-copy-execution-20260908-v69/`. This is not proof of
map-stored pointer authority or successor application continuity.

Both the stack-local and non-stack copy paths now restore the intrinsic through
one helper. Stack destination alignment is retained from the original alloca
and checked constant subobject offset. Add the final argument `stack-copy` to
the fixture command to exercise the earlier stack-local path. Its emitted BPF
is identical to the executed v69 operation; the v70 source and compiler identity
are retained in `results/llvm-stack-copy-preservation-20260908-v70/`.
