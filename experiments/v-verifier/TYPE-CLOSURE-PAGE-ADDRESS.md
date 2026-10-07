# Head-page tagged-mapping closure, 2026-10-07

**`page_address_in_vma`: one new configured-image source function admitted
and running.** Two separate four-vCPU KVM guests compare **2,048 source
returns and forty-word states, zero differences**, including 36 successful
address results and 2,012 original `-EFAULT` results. Exact-object canonical
stock admission and M2's source/BTF/body/execution join both succeed.
All four program bodies survive. The function is outside the BusyBox trace;
this adds zero traced coverage.

This is a closed private head-page caller, not general decoded-pointer,
file-backed mapping, tail-page, RCU or MM-lifetime admission. The compiler
preserves all encoded field bytes and source decisions. No source body is
hand rewritten, verifier rule/limit changed, native dependency imported,
runtime validation added or broad rollout performed.

## Original closure and valid caller relation

Pinned source Linux: `2d3e88d9fb7725029ffa85e56a6374b204d77a57`, LLVM 18.1.3.
Original IR SHA256:
`d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`.
Raw source BTF SHA256:
`2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
The source closure is one complete original IR body, with no callees,
imported globals, assembly or indirect calls. Its saved configured-image
symbol is present; the changed shared ELF is neither used for type generation
nor re-pinned. The separate oracle compiles the original x86 body.

The eBPF driver constructs whole source-layout 256-byte folios and 192-byte
VMAs through libbpf C BTF declarations. Its two persistent 88-byte anonymous
objects are real test-owned data-map storage, with actual self-root pointer
identities. They are not native Linux objects or a fabricated nonzero scalar.
The selected source closure exposes no construction export. This fixture
establishes ordinary bounded lifetime for its own objects; unused Linux
reference, locking and allocation protocols are not exercised.

Every call supplies `&folio` and `&folio.page`, which have the exact same
SSA address in this head-page context. All four low tags are stored in the
actual mapping field as an aligned base plus tag. The inputs vary absent,
matching and different VMA anonymous roots, sixteen folio indices, four VMA
page offsets and one-/eight-page virtual ranges. File pointers are NULL.
Original tag checks, decoded root comparisons, page-offset calculation,
range/error branches and 64-bit return remain in the source body.

CASE reports a success predicate; STATE retains the **entire original
64-bit return**, including `fffffffffffffff2`, plus folio index, VMA offset,
start/end, whole encoded-word preservation, normalized anonymous/root
identities and file absence. All remaining state words are initialized and
compared. Pointer identities compare logical objects across the separate
executions, not unrelated process/JIT addresses.

## Compiler forms and soundness

The [tag design](../../docs/idioms/tagged-pointers.md) now covers three local
facts, each proved from actual complete callers in C++ LLVM passes.

1. **Nested scalar projections.** The same ordinary loaded mapping word
   supplies both masks 1 and 3. Carry its largest proven projection `t`,
   then retain `t & 1` and `t` in the source callee. Since proper low masks
   are nested, `(word & M) & Mi == word & Mi`. Different loaded words,
   volatile/atomic loads, unknown aliases and differing reaching stores
   remain excluded. The encoded field itself is unchanged.
2. **Private argument equality.** Every direct caller supplies the identical
   SSA pointer for the folio and page positions. Send it once in a reduced
   private ABI and map both source arguments to it. Ordinary LLVM optimization
   simplifies the head-page pointer difference to zero. This does not
   truncate the result or replace an arbitrary tail-page subtraction.
   Public/address-taken, conflicting, self-recursive, musttail, bundled, copied/special ABI slots,
   differing parameter attributes, noalias and inconsistent-debug-prototype
   cases are excluded.
3. **Actual decoded base capability.** Every caller's reaching store is
   exactly `p+t`, where `p` is its aligned real global base and the complete
   offset lies in `[0,3]`. The source selects `word-1` precisely when
   `word & 3 == 1`. On that alternative `t == 1`, so the address is exactly
   `p`. Pass that actual capability and retain the original source condition
   and NULL alternative. Other field-word uses and root loads remain.
   An offset with extra higher bits cannot use this rule. This grants no
   authority from an unknown integer and does not establish a new pointer kind.

The resulting actual private BTF prototype has four parameters:
`folio *`, `vm_area_struct *`, unsigned 64-bit `tag_bits`, and
`unsigned char *byte_base`; it returns the original unsigned long.
The source page formal is a local debug alias after ABI reduction. Surviving
formals retain their real source types and updated positions. LLVM, callers
and BTF agree; a stale source parameter number cannot collide with `tag_bits`.
The named original source body remains static and directly called.

The base recovery runs before the existing verified scalar-index form
outlines fixture tag offsets. Its helper is an ordinary compiled direct BPF
body returning its scalar argument; no pointer crosses that helper call.
The stock verifier follows every body. No L1 decoder or opaque service is
required for this closed private subset.

## Executed failures and compiler diagnostics

The first four-vCPU source control completes its native 2,048 cases but
does not recover the caller relation. Stock eBPF admission rejects:

```text
R5 bitwise operator &= on pointer prohibited
processed 149 insns (limit 1000000) max_states_per_insn 0 total_states 4 peak_states 4
```

The first equality experiment exposes a debug ABI collision after LLVM
eliminates the redundant argument. LLVM verification stops before KVM.
That failed build and a subsequent host API compile error are retained;
neither is a verifier rejection or execution claim.

The corrected ABI/scalar-projection form gets past both source masks but
does not preserve the decoded base relation through pointer-offset state:

```text
R4 min value is negative, either use unsigned index or do a if (index >=0) check.
processed 230 insns (limit 1000000) max_states_per_insn 1 total_states 10 peak_states 10
```

Its native oracle again completes 2,048 cases, including 36 successes.
There is no paired execution for either rejected object. The successful
base form removes neither source guard nor error path; its exact source
producer relation proves the selected view without inserting a bounds check.

The final tag/base host regression compares **254 inputs / 1,524 scalar
observations, zero differences**, retains thirteen excluded reader controls,
and verifies idempotence. A higher-offset producer reads a distinct byte:
it retains its original decoder and must not receive the base parameter.
The ABI regression compares **256 inputs / 3,072 observations**, zero
differences, eight excluded controls and idempotence, including a real debug
prototype with a surviving third source parameter. Final review added two
controls: equal actual pointers supplying distinct `byval` copies, and equal
pointers whose formal read/write attributes differ. Both retain separate
formals. The source closure was rebuilt and rerun with those exclusions.
These are compiler diagnostics, distinct from the real-source KVM proof.

The combined read-only source/storage audit also records four assembly-free
explicit-CPU-index candidates. Initialized data expands conservatively to
5,287 function references and 6,121 storage dependencies; these are **not
measured complete callee closures**. Their offset table needs a real instance
producer contract. This audit supplies no per-CPU admission or execution.

## Evidence and identities

The execution bed is Linux
`7.1.8-00303-g48cdc9785170 #108 SMP PREEMPT_DYNAMIC`, GCC 13.3.0 / ld 2.42,
image SHA256
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`.
Executing stock verifier source SHA256:
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
Archived metadata identifies this retained image, not the current checkout
verifier. Native and eBPF guests each report `V_CPUS=4` and successful
completion. Exact-object canonical admission uses image SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`,
config SHA256
`758a32380d2a6aa473041b4ddf06d448bfc3982d3e40f20d168f6f666c10e906`.
The canonical image has no syscall test_run support; actual paired execution
uses the separately identified stock bed above. Both admission logs report:

```text
processed 744 insns (limit 1000000) max_states_per_insn 4 total_states 48 peak_states 48
```

Compressed raw evidence:

- `results/v-page-address-base-2d3e88d-20261007.tar.gz`: original/native/BPF
  artifacts, compiler/fixture snapshots, both execution logs and full states,
  graphs, actual private prototypes and image identities.
- `results/v-page-address-canonical-admission-2d3e88d-20261007.tar.gz`:
  identical object, canonical loader/log, four verified bodies and joined result.
- `results/v-page-address-type-controls-2d3e88d-20261007.tar.gz`:
  two executed rejection contexts, pre-KVM failures, all host regressions
  and the source/storage audit.
- `results/v-private-argument-equality-copy-attrs-20261007.tar.gz`: final
  3,072-observation ABI regression, including copied and differing-attribute
  controls, plus compiler/fixture/binary snapshots.

File-backed success, a different page argument, public caller contracts,
shared tagged publication, actual Linux owner/refcount/RCU protocols and
concurrent MM reclamation remain unproved. The previous tree failures remain.

**End counts: +1 accepted/running configured-image source function, +0
BusyBox-traced. V totals 16 accepted/running, eight traced, 29,504 paired
cases. Final selected closure classes (a)/(b)/(c): 0/0/0. The two executed
rejected contexts are 0/2/0; pre-KVM failures have no load class. No broad
cohort recount or all-eBPF boot is claimed.**
