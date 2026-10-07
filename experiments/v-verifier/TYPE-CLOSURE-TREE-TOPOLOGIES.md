# Postorder sibling paths and executable word observations

This continuation tests the complete original `rb_first_postorder` and
`rb_next_postorder` closures on four banks of private acyclic tree inputs.
It addresses two concrete gaps in the
[parent-word pilot](TYPE-CLOSURE-PRIVATE-PARENTS.md): no successor result
reached node d, and LLVM folded the parent-word preservation flags under the
source readers' readonly contracts. It is a scoped idiom pilot, not rollout.

## Input and observation contract

The eBPF fixture owns four distinct whole source-BTF `rb_node` objects and
the source root layout. Neither selected closure exports a constructor.
The fixture initializes their original child and complete parent/color
fields; it implements no traversal. The original source algorithm runs
ordinarily inlined into this admitted owning fixture. Native source IR runs
separately with identical logical inputs in another four-vCPU KVM guest.

`--tree-expanded` selects 1,024 inputs per algorithm. The low three bits
choose base child shapes, bit 3 selects color, bit 4 selects the source NULL
path, and bits 5–7 choose the input node with the existing priority. Bits
8–9 select four banks. Bank zero retains the old shape construction. The
other banks place d under either side of c, or under b's left side, where
the selected child shapes permit it. In particular, b can now have a sibling
c whose left or right child is d. Some shape/bank combinations describe the
same graph; this is not a census of all trees or source CFG edges.

Each case reports its result identity and forty-word state: root/input/result
identities, shape/color/bank, every child identity, logical parent/color
fields and four complete-parent-word equality flags. The final equality
observations use **volatile eight-byte reads of the actual original fields**.
The compiler must retain those reads and the comparisons feeding the flags.
They are fixture instrumentation, not an edit to either source algorithm.
Other reporting identities remain normalized because native and eBPF
allocations have different addresses.

The read-only C++ regression
`experiments/v-verifier/test_tree_word_observations.cpp` uses LLVM's API to
require four distinct actual 24-byte node allocations, four volatile full-word
loads, equality comparisons and dependent flag stores at the request's four
flag positions. The earlier archived expanded fixture reports zero such
observations and fails this diagnostic. A constant flag is not a byte
observation. This test is not an admission checker or compiler proof.

## Generic compiler support and soundness

The existing private encoded-slot rule still proves all candidate producers,
dominating initialization, exact writes, private extents and nonescape.
This step supports two LLVM forms that previously excluded these closures:

1. A target-generated Boolean `bpf.passthrough` condition is a memory-free
   marker. The pass recognizes it only with an i1 result/value and no
   private-address bits in that value. The marker stays intact. Pointer-valued
   or address-carrying forms and unknown read-only calls remain excluded.
2. LLVM classifies volatile reads as possible memory effects. A nonatomic
   eight-byte volatile read whose finite addresses resolve to actual
   unescaped private RAM cells cannot write those cells. It therefore leaves
   the encoded-word/base invariant unchanged. Its instruction, volatility
   and order remain. The decoder itself still requires a nonvolatile read;
   public/MMIO, atomic and unresolved observations remain excluded.

These are structural C++ rules in
`tools/componentizer/idioms/private_encoded_slots.h`, not symbol-specific
exceptions. The source's complete word stores remain unchanged, while
compiler-private pointer slots carry their proven decoded bases. Induction
over the original stores establishes the relation. The added observations
read the same live bytes without updating them; the Boolean marker creates
no pointer authority. Source branches, loads, traversal backedges, layout and
prototype remain. No L1 operation is needed for this finite private-RAM
subset. Public construction, publication and lifetime need compiled owner
exports and their own contracts.

Host C++ controls cover three supported forms and eighteen exclusions,
including the new public/atomic observations and address-carrying markers.
They check original store operands, volatile read addresses/qualifiers and
idempotence. Unknown producers, missing initialization, partial writes,
escapes and unknown effects still exclude recovery. Host tests are diagnostics;
execution claims below come from KVM.

## Results and controls

Both final selections pass stock admission and match their separate native
oracles on **2,048 paired inputs and forty-word states, zero differences**.
All four full-word observations survive in each final IR and all **8,192
executed word-equality flags** equal one. The fourteen unused state words
remain zero. Each algorithm's original 256 return/state records match its
earlier archived records exactly, in both native and eBPF logs.

| Complete original algorithm | Paired cases | Admitted | Running | Final source/helper instructions | Stock processed instructions |
| --- | ---: | ---: | ---: | --- | ---: |
| `rb_first_postorder` | 1,024 | 1 | 1 | 10 / 9 | 8,189 |
| `rb_next_postorder` | 1,024 | 1 | 1 | 21 / 9 | 6,429 |

The read-only inline census counts actual surviving instructions, not debug
intrinsics. Both final objects contain `tree_closure_driver`, `tree_fixture`
and `__ebpfos_pointer_offset_index`; there are no source imports. The source
helper is `rb_left_deepest_node`. For each object, execution and canonical
verifier logs report the same instruction/state metrics:

```text
first: processed 8189 insns (limit 1000000) max_states_per_insn 47 total_states 705 peak_states 241 mark_read 0
next:  processed 6429 insns (limit 1000000) max_states_per_insn 20 total_states 473 peak_states 235 mark_read 0
```

Final object SHA256:

```text
first: 06cbe66419b8c6fd3a92e3ddaad462527d6289ea0a003ad337da570834bc9781
next:  1107bb66c49b40a9f0d752c3d30200c29322de2736fcb3cb8601b97711b89a6f
```

The successor recovers one decoder, four cells and nine original word
producers. Both guests return d on seeds **391, 399, 647 and 655**, exercising
the sibling's left and right descent with both colors. This was absent from
the previous 256-case successor selection. Return distributions match:

| Result identity | First-node cases | Successor cases |
| --- | ---: | ---: |
| NULL | 512 | 832 |
| a | 128 | 80 |
| b | 160 | 48 |
| c | 64 | 60 |
| d | 160 | 4 |

Initial expanded runs matched 2,048
logical states and admitted both exact objects, but their readonly word flags
were folded. Those archived runs are superseded for dynamic byte observation.
Their raw results remain; they are not presented as four executed word checks.

The first expanded successor control used the old intrinsic exclusion:
1,024 native cases, zero paired cases, decoder recovery zero, stock rejection
`R4 bitwise operator &= on pointer prohibited` (311 processed instructions).
The subsequent volatile-observation control exposed the memory-effect
classification: the same native/paired counts and rejection, 330 processed
instructions. Both controls have classes (a)/(b)/(c) **0/1/0**. They retain
their actual source/compiler snapshots and failures; no retired generator
was restored or called.

The stock admission checker is unchanged by V. The committed report checker
is snapshotted with its identity for each final selection. Without a root
inlining replay, its default join rejects `measured source root absent from
verified program`. The actual surviving inline-source instruction census is
retained, but this pilot supplies no root replay and adds no confirmed source
coverage. Ordinary inlining does not establish a separately callable export.

## Evidence and limits

Source is canonical `20261006-2d3e88d9f`, linked IR SHA256
`d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`,
raw BTF SHA256
`2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
Execution uses retained Linux
`7.1.8-00303-g48cdc9785170 #108 SMP PREEMPT_DYNAMIC`, image SHA256
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`,
stock verifier source SHA256
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
Saved image-source metadata comes from prior recorded runs. Canonical
admission uses image SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
LLVM 18 and recorded libbpf compile/load identities are in each raw archive.

Run each root with the same build directory:

```sh
python3 experiments/v-verifier/run-list-closures.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --results results/v-tree-next-expanded-words-2d3e88d-20261007 \
  --fixture tree-next --tree-expanded \
  --btf /workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf \
  --allow-root-inlining --pointer-low-bits --private-encoded-slots \
  --image .build/kernel-x86_64/arch/x86/boot/bzImage
```

For the first-node selection, use `--fixture tree-first`, its own results
name and omit `--private-encoded-slots`. Load each exact resulting object
with `experiments/m2-busybox-set/load-closure.py --object ... --out ...
--build .build/v-type-closures`. Native Linux is solely the separately run
oracle; no source algorithm executes through a native dependency.

The pilots do not prove insertion/balancing, arbitrary graph sizes, shared
mutation, publication, RCU protection, reclamation, public pointer returns,
all concurrent schedules or an all-eBPF boot. All six type designs remain
written; RCU and user-copy complete closure proofs remain open.

Compressed raw archives under `results/` contain source/compiler snapshots,
original and lowered IR, full KVM output and verifier logs. Each canonical
archive contains the exact object used in its paired execution. Completed
expanded directories were removed after every archive member was read back.

| Archive | SHA256 | Bytes |
| --- | --- | ---: |
| `v-tree-next-expanded-2d3e88d-20261007-boolean-marker-control.tar.gz` | `12bc6d95d5d01e9444b62b9fb78f7bc7b6576f0d84bcf949a0228149a58d70bc` | 35,142,919 |
| `v-tree-expanded-unit-20261007.tar.gz` | `abf8bf89921cdd5ca3e39fd6b4cb5cd51612cb1d353d0d2592433f2ea1f05977` | 7,024 |
| `v-tree-next-expanded-2d3e88d-20261007.tar.gz` | `4614108c37cac4ea9f7cc9760f52c409ade123f22018cac38ff586d9b490cad8` | 35,167,502 |
| `v-tree-next-expanded-canonical-20261007.tar.gz` | `d85e90224ae37b4dda5a6da7b70a03ab6c64dcfc3275689fb0f4cbb8415e07d0` | 2,448,543 |
| `v-tree-first-expanded-2d3e88d-20261007.tar.gz` | `39bf5841ce1af4ee8a6edd1ba290ccd02729811737fc96d871f3677c09b6e50c` | 30,594,673 |
| `v-tree-first-expanded-canonical-20261007.tar.gz` | `488ee6f97c5addda036807abb4f1b417fc0f86a72784309f08efb5e321e834b0` | 2,446,953 |
| `v-tree-next-expanded-words-2d3e88d-20261007-volatile-effect-control.tar.gz` | `6fad70334ceaf9ec393cf255ee7f491dc67f1497da8c6a89f7d766be55440bd0` | 35,148,556 |
| `v-tree-expanded-observer-unit-20261007.tar.gz` | `cce6b73382ddb112c6f57a598a05c71a1cf8aa0284e1ea8cf1948f2e94be174e` | 4,623,778 |
| `v-tree-next-expanded-words-2d3e88d-20261007.tar.gz` | `7bf2e21bdcd5e05de1a6131238637890bc5cf0dfaea6764bf0e469a8042d7d07` | 35,171,638 |
| `v-tree-next-expanded-words-canonical-20261007.tar.gz` | `b82341ca97a21139dcdfacf9c4640486099a8711e373f61c2877086ac528fe10` | 2,448,618 |
| `v-tree-first-expanded-words-2d3e88d-20261007.tar.gz` | `bfc408b41e86692673b73e86464b668b4cb20c547a0f82568e6acc848752da3b` | 30,608,405 |
| `v-tree-first-expanded-words-canonical-20261007.tar.gz` | `294a5065d7f44f07d3f091566e153a2e3bbea4aa7f4b5074046f06e73a1f7004` | 2,448,300 |

All six designs are written. Confirmed source counts below exclude the
inlined tree diagnostics and partition eighteen unique functions; the same
source body can demonstrate more than one type idiom without another count.

| Idiom | Design written | Pilot source functions / subset | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Lists/container/records | Yes | Two VMA list predicates, two augmentation rotations, `rb_iter_head_event`; postorder pair diagnostic | 5 confirmed + 2 diagnostic | 5 confirmed + 2 diagnostic |
| Per-CPU | Yes | `arch_set_cpu_capacity`, `arch_scale_cpu_capacity`; explicit-index owned instances | 2 | 2 |
| RCU-protected pointers | Yes | Audited `get_task_cred`, `__get_file_rcu`, `__legitimize_mnt`; complete protection closures open | 0 | 0 |
| User copies | Yes | Audited `check_zeroed_user`, `_copy_from_user`; `memdup_user`/`strndup_user` owner/fault closures open | 0 | 0 |
| Tagged pointers | Yes | `folio_mapping`, `folio_anon_vma`, `page_address_in_vma`; private tree decoding also diagnostic | 3 | 3 |
| Unions/bitfields/flag predicates | Yes | Two VMA merge predicates, `tracefs_d_revalidate`, two event readers, three VMA writeback predicates | 8 | 8 |

**End counts: two selected final closure algorithms admitted / two running,
2,048 new paired cases, classes (a)/(b)/(c) 0/0/0. The two failed controls are
0 admitted/running, classes 0/2/0. Confirmed V coverage remains 18 accepted/
running configured-image source functions, eight BusyBox-traced and 33,600
paired cases; headline gain zero. The ledger's four successful diagnostic
selections across two unique tree algorithms total 2,560 paired cases.
Superseded expanded readonly inspection runs are archived separately.
No whole-cohort class recount or all-eBPF boot is claimed.**
