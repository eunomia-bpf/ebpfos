# Source-created pointer-union descriptors, 2026-10-07

The complete original `bpf_dynptr_init`, `bpf_dynptr_set_rdonly`,
`bpf_dynptr_adjust` and `bpf_dynptr_data` bodies are compiled, admitted and
running in four-vCPU KVM. **2,048 paired returns and forty-word states match
the separately run native source oracle, with zero differences.** The exact
object also passes canonical stock admission and the unchanged
source/body/execution checker. This proves a private LOCAL descriptor's
active pointer alternative, transitions and returned pointer identities.
Dereferencing an adjusted returned view remains rejected and unproven.

## Verifier-native form and soundness

Use a complete owned backing allocation and the source constructor export.
The constructor stores the actual live pointer, the LOCAL discriminator,
the bounded initial offset and size in the exact source layout. Subsequent
compiled exports consume that representation. No integer is guessed to be
a pointer, no native function is imported, and no Linux body is rewritten.

The descriptor is the complete **16-byte `bpf_dynptr_kern`**: its first
eight bytes are a pointer union, followed by the encoded size at byte eight
and the offset at byte twelve. Only the `data` alternative is active here;
the driver passes actual 64-byte private backing storage or NULL. Source
exports establish and preserve the LOCAL type bits and read-only flag.
Layouts and enum values come from frozen matching BTF through libbpf's C API.
The extractor's generic enum option supports ENUM and ENUM64; Python only
orchestrates and reports.

The ordinary compiled calls preserve a stock `map_value` capability in the
descriptor's full-width pointer field. The original `bpf_dynptr_data` source
has the configured BPF_CALL wrapper ABI: five i64 arguments and an i64
return, with the descriptor argument converted to a pointer and the returned
pointer converted back to i64. Those casts preserve the live capability in
the executed BPF registers. They do not synthesize provenance or bounds.
These are direct calls to the compiled source body, not calls to a stock
dynamic-pointer helper or an L1 descriptor service.

The original type dispatch, null tests, bounds tests, offset arithmetic and
error results remain. All four source exports are leaves in the pinned IR,
without assembly, other source callees or global storage dependencies.
The program has six named bodies: driver, fixture and the four exports.
Ordinary LLVM optimization may specialize private caller context; there
are no per-function compiler rules, replacement bodies or new runtime
admission guards. No L1 operation is needed for this private subset.

## Inputs and observations

The driver constructs every descriptor through `bpf_dynptr_init` and marks
the second group's descriptors through `bpf_dynptr_set_rdonly`. Each group
contains 1,024 inputs: sixteen initial offsets, sixteen operation profiles,
two backing-byte patterns and live/NULL backing. The source setter runs
1,024 times; the constructor and adjuster each run 2,048 times. The data
export runs three times per input, **6,144 calls**.

Profiles include ordinary and empty slices, reversed bounds, end beyond the
logical size, 2^32 and UINT64_MAX inputs, zero-length views at the end,
oversized view lengths and view offsets beyond the end. All adjustments
run the original source algorithm; read-only descriptors still allow
descriptor adjustment, while their mutable data query returns NULL.

The observed adjustment results are **704 successes, 1,152 -EINVAL and
192 -ERANGE**. There are 384 non-NULL data results before adjustment and
384 after it, including 96 valid empty views after adjustment. The final
one-byte query returns a non-NULL view on 448 inputs. These views are
observed by fixture identity, without exposing unrelated native addresses.
The admitted test does **not** dereference those returned views.

Instead, it loads the unchanged full-width `data` alternative and reads its
first backing byte when non-NULL. This performs 1,024 real pointer-field
dereferences. It also observes every backing byte through volatile loads:
**131,072 paired backing-byte observations**. The final IR contains sixty-five
volatile byte-load sites (sixty-four unconditional, one conditional), three
volatile pointer-load sites and the descriptor's volatile scalar
observations. Guards and other state comparisons are logical observations,
not independent volatile reads. Forty-word states include encoded flags,
offsets, errors, pointer identities, query inputs and all backing bytes.
An independent report checks all states against the API's mathematical
contract, in addition to native/BPF equality.

## Retained returned-access failure

The first control dereferenced the source's final one-byte view. Native KVM
completed all 2,048 inputs; the composed BPF program admitted and ran none.
Stock rejected it with:

```
R0 unbounded memory access, make sure to bounds check any such access
```

The raw trace retains `map_value(map=closure.bss,ks=4,vs=80,imm=8)` in the
descriptor's pointer field. However, a 32-bit reload of the upper half of a
stack slot at descriptor offset twelve has range 0..0xffffffff. Adding it
to the backing pointer loses the usable access bound. The source's logical
size checks do not recover that initial-offset relation. The failure occurs
at the actual returned-view byte load, after 3,072 processed instructions.

The succeeding test separates transitions/identity from dereference rather
than claiming this rejection fixed. Its original pointer alternative remains
usable; its adjusted returned pointer still lacks a demonstrated access
contract. A future generic IR design must preserve the scalar slot's bounds
and the offset/extent relation, while retaining original storage bytes,
volatile widths, neighboring fields and public type layout. BTF layout alone
cannot supply those facts. No added runtime bounds check, larger allocation,
verifier change or bytecode rewrite is used here.

## Identities, evidence and counts

Source: canonical `20261006-2d3e88d9f`, Linux
`2d3e88d9fb7725029ffa85e56a6374b204d77a57`, LLVM 18.1.3. The frozen raw BTF
SHA is `2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`;
the shared ELF's later replacement is not used as layout input.
The source IR SHA is
`d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`.

Native original x86 IR and compiled BPF run in separate four-vCPU KVM guests
on the retained execution image
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`.
Its stock verifier release identifies
`48cdc97851709d4851015923566107d7a905c752`, verifier source SHA
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
Canonical exact-object admission uses image
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Both admissions process 5,712 instructions, maximum ten states per
instruction, 405 total/194 peak states, unchanged 1,000,000 limit.
Object SHA:
`0213bf8b6ae6e41303fff06a289fdcaa93f5cf5c799abfc83e7864df89161092`.

| Raw archive | SHA-256 | Verified payloads |
| --- | --- | ---: |
| `results/v-dynptr-views-2d3e88d-20261007.tar.gz` | `b0cede58f54ff93d956d8d4e1ba33d4cfc16256ef3879cb75a1274e926d2e4be` | 54 |
| `results/v-dynptr-views-canonical-20261007.tar.gz` | `ad6a3ac459d65c4b7bc89dc79e6e9dbe640b8dda0591b5aa40646b59106e2621` | 9 |
| `results/v-dynptr-views-2d3e88d-20261007-returned-access-control.tar.gz` | `56ef5c6b82530354fa76f6b36949f1f382ab7102fd67135acb1e385317ef6bb6` | 50 |

Every compressed payload was read back and checked before removing the
expanded directories. Sources, complete closure IR, object, identities,
native/BPF logs, raw verifier logs, full states and contract accounting are
retained. `results/v-dynptr-views-join-20261007.json` records the unchanged
checker result; `results/v-dynptr-archives-20261007.json` records compression.

This adds four V confirmed configured-image functions, zero BusyBox-traced
functions and 2,048 paired inputs: **V total 23 confirmed admitted/running,
eight traced, 40,000 paired cases**. The constructor and read-only setter
already occur in U's admitted closures, so only **two functions are new
across lanes**, before M2's deduplicated join. This is not a cohort recount.
Successful program classes (a)/(b)/(c): **0/0/0**; one composed returned-access
control program: **0/1/0**, not four separately established root failures.

General returned-view dereference, independent public exports, ring-buffer/
SKB/XDP/file alternatives, resource lifetime, concurrency, readonly memory
permissions and verifier-owned dynamic-pointer kinds remain unproven.
The descriptor flag is source API behavior, not a general write-authority
grant. RCU and user-copy closure counts remain zero. No all-eBPF boot or
broad type-idiom rollout is claimed.
