# Native C dynptr argument role

## Question and setup

Can a Native C formal typed as `struct bpf_dynptr *` keep its ordinary C
pointer contract rather than being assigned a verifier-managed BPF stack
handle role?

The reference is the passing Native49/AOT51 cohort: **2,042 verified C
definitions of 21,236**, with 2,638 variadic and 1,753 BTF-prototype recorded
first rejections. These whole-image numbers are unchanged. The preceding
[VABI callback replay](../2026-11-02-vabi-callbacks/analysis.md) exposes other
ABI cases; this experiment selects **all 18 canonical BTF-prototype roots**
whose passing cause is `arg#0 has invalid combination of tags`. All 18 are
public dynptr-interface bodies. The selection is fixed before candidate
loading and is retained with its original root, entry and diagnostic identity.

The existing source extractor/compiler recompiles those exact Native49 LLVM
definitions, with two workers. Existing census packaging, original constant
providers and constant-pool preparation produce one common set of BPF objects,
frames and automatic verified-then-trusted plans. No production function
receives a new annotation. The original load decides the tier; VERIFY's
original-verdict exporter retains detailed retries only as diagnostics.

The paired native validator kernels use a complete retained network-config
Kbuild cache and its existing compiler-plugin recipe. The baseline refreshes
six source objects plus version/boot artifacts; the candidate rebuilds `btf.o` and version/boot artifacts.
Only the dynptr role change differs in verifier behavior. Both kernels receive
identical prepared class objects. Each guest uses 2,048 MiB. This is a matched
focused replay of passing-image definitions in current validators, not a new
Native49 whole-image build, replacement execution or verified-share result.
No `tools.eval measure` runs. Exact inputs and recipes are in
[config.json](config.json); raw receipts are under
`results/vabi-dynptr-2026-11-03/`.

## Generic repair

The existing dynptr argument predicate now also checks the calling convention.
It reserves `ARG_PTR_TO_DYNPTR` for BPF formals. Every Native-frame C formal
instead goes through the existing declared-pointer rules: size, nullability,
qualifiers, typed-object matching, and argument write authority. A public
opaque C carrier does not itself establish a managed BPF stack handle.

The rule applies to every such formal, including liveness and qualified-pointer
classification. It introduces no function list, production annotation, runtime
instruction, native-tier transfer, provider-effect permission or typed-store
exception. Native C frame metadata describes an ABI, not the native tier.
Ordinary BPF calls keep their existing dynptr protocol. Payload pointers and
VM-managed dynptr state gain no new capability from this entry rule.

## Matched results

All 18 roots compile, prepare, load and export in both arms. There are no
pipeline failures, missing root associations or native transfers.

| Outcome, 18 fixed roots | Before | After |
| --- | ---: | ---: |
| Original invalid-tag-combination cause | 18 | 0 |
| BTF-prototype first rejection, all causes | 18 | 11 |
| Verified | 0 | 3 |
| Trusted | 18 | 15 |
| Native or pipeline failure | 0 | 0 |

`bpf_dynptr_is_null`, `bpf_dynptr_is_rdonly`, and `bpf_dynptr_clone` now have
actual verified root manifest entries, each paired with its trusted baseline.
These are bounded scalar/carrier operations; no claim of payload access,
attached replacement execution, or whole-image admission gain follows.

The remaining 15 roots fail next on:

| Successor rejection | Roots |
| --- | ---: |
| BTF/dynptr call-side protocol | 11 |
| Pointer provenance | 3 |
| Native-call contract | 1 |

The eleven call-side cases literally require a pointer to a BPF stack dynptr
or a const dynptr handle. They reach `bpf_dynptr_slice` or
`bpf_dynptr_slice_rdwr`; accepting a C entry does not supply that separate
call proof. The pointer cases are `bpf_dynptr_slice`, `bpf_dynptr_size`, and
`bpf_dynptr_adjust`, which reach scalar-address dereferences. The contract
case is `bpf_dynptr_file_discard`, at `freader_cleanup`. These failures remain
trusted. [results.csv](results.csv) retains every paired cause, errno, tier,
instruction and raw receipt; helpers do not add root-count credit.

## Focused validation and limits

All **six host tests pass**. The extended existing predicate test exercises
actual BTF struct and forward dynptr declarations: the ordinary BPF role
remains present, while Native C does not acquire it. This is predicate
coverage, not a claim of new ordinary-BPF KVM execution coverage.

The focused paired KVM test passes **ten loads**, five per kernel. The two
valid Native C controls compare the address and read the carrier within its
16-byte extent; both newly verify. Three candidate negatives remain trusted:

- A typed BTF pointer store without field authority is rejected.
- A volatile read at offset 16 is outside the 16-byte object and is rejected.
- A typed native `file` object cannot be passed to a writable opaque memory
  interface: `fixed memory cannot erase typed write authority` remains enforced.

The typed-object control uses the actual paired-image `file` and dynptr type
closure, emitted by the existing BTF-header tool. It does not invent a record
layout or relax prototype matching. The control only loads/exports; no rejected
body executes and no replacement is attached. Successful receipts are
`unit.log`, `controls-native-types.log`, and the corresponding KVM directory.

Initial control assumptions were wrong: an untyped memory-pointer store was
not a typed-pointer-store negative; the Native exporter also made an intended
ordinary-BPF control a Native entry; incomplete typed-record fixtures could
not establish write authority. Their failed receipts remain under `controls/`
and `controls-typed/` and supply no validation credit. The final controls test
typed BTF values and an actual complete native record. Early build-cache
attempts were stopped before any loads after a followed source symlink and
missing cached objects were detected; the final pair uses the complete cache.

Next VABI work is the C-call versus BPF-dynptr protocol boundary exposed by the
11 successor cases, plus the remaining generic BTF/ABI shapes and wider
variadic replay. A C-call proof must preserve provider, lifetime and resource
obligations. Native-call contract derivation stays with VERIFY; pointer and
other successor classes stay with their owners. The prior 16-root variadic
replay remains the scoped evidence for that class; no new variadic repair or
all-2,638 result is claimed here.
