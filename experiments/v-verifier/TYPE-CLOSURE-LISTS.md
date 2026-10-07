# List-predicate source closures, 2026-10-07

Two real BusyBox-cohort functions are compiled with their complete source
callee closures, admitted by the stock verifier, and executed by an eBPF
driver in four-vCPU KVM. Their results match the original Linux source
closures run natively in a separate four-vCPU guest: **768 cases, zero
differences, no external source dependencies**. This is a predicate subset;
traversal, container-of conversion and concurrent MM lifetime remain unproven.

| Original function (`mm/vma.c`) | Source definitions in closure | Cases | True results | Admitted | Running |
| --- | ---: | ---: | ---: | ---: | ---: |
| `is_mergeable_anon_vma` | 1 | 256 | 176 | 1 | 1 |
| `reusable_anon_vma` | 1 | 512 | 4 | 1 | 1 |

The original LTO build already inlined each function's source callees. No
callee is cut or replaced for this experiment. Both roots remain direct
BPF subprograms, with `noinline` applied consistently to both test arms.

## Extraction, inputs and execution

Input is the matching-image canonical cohort
`/workspaces/canonical/20261006-2d3e88d9f/`: Linux source pin
`2d3e88d9fb7725029ffa85e56a6374b204d77a57`, 1,012 roots, LLVM 18.1.3.
Original `linked-ir.bc` SHA256:
`d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`.

Standard `llvm-extract --recursive` selects the two source closures and
removes unrelated module-level assembly. The C++ extractor walks definitions,
direct callees and referenced globals; it rejects unresolved indirect calls,
external source bodies/storage and unsupported aliases. Selected instruction
assembly is preserved for LLVM MC lowering. It removes native target and
function-entry profiling attributes at their IR origin, normalizes calling
conventions, and lets ordinary O2 optimize without source size attributes.
These changes apply to both arms; no source branch or operation is deleted.

The libbpf BTF dumper produces actual source layouts for the test fixtures:
`vm_area_struct` 192 bytes, `vma_merge_struct` 136, `anon_vma` 88, `file` 168.
These selected closures have no constructor exports. The test driver builds
private, valid fixture records itself; Linux function bodies come exclusively
from the original IR. Its entry input contains only `(function, seed)`.
Mutable VMA/merge/list records are caller-stack objects, with read-only
fixture identities in the BPF object's data. No guest-native object is used.

The fixtures cover empty, singleton and multi-node lists, nullable and equal
or unequal anon identities, both merge directions, adjacency/page-offset,
file identity and flag compatibility. `READ_ONCE` remains a volatile load.
Pointer returns are compared by fixture identity, never cross-guest numerical
addresses. The merge fixture uses one VMA; distinct forked middle and
copied-from VMAs are outside this tested subset. Positive and negative
results occur for both roots.

The final object retains five subprograms: the entry driver, two fixture
constructors and the two real Linux roots. All calls are direct; the final
closure audit finds no external source dependency. The verifier processes
7,826 instructions against its unchanged 1,000,000 limit, with seven maximum
states per instruction, 604 total states and 167 peak states. JIT output is
1,827 bytes over five subprograms. Every one of the 768 input/result rows is
present in both guests and matches, including the per-input keyed comparison.

The native oracle is the original x86 Linux source closure, including its
original instruction assembly, statically linked with the same fixtures and
run as a process inside the separate native Linux guest. This tests these
memory-only source closures; it is not a live MM subsystem test or an
all-eBPF boot. The eBPF arm executes the complete BPF closure through ordinary
`BPF_PROG_TEST_RUN`, with no substitution or external native callee.

## Generic private bit-update lowering

`reusable_anon_vma` contains `btsq` to build a local flag mask. The pilot
pipeline uses LLVM MC to decode register-indexed, non-LOCK memory
`BTS/BTR/BTC` in 32- or 64-bit form. Lowering requires a naturally aligned
alloca whose pointer has not escaped before the instruction. It emits signed
bit-string word addressing, a volatile word load, the bit update and a
volatile store, preserving compiler memory barriers around the sequence.
The index can select another word, including a negative word offset; it is
not incorrectly reduced to an in-word shift alone.

Splitting a shared word update could expose an interrupt race, so shared or
escaped storage, unaligned addresses, LOCK forms and unsupported constraints
are rejected. No machine instruction is hidden from the verifier. O2
unrolls the source's three-iteration flag-mask loop; six remaining empty
compiler barriers emit no machine opcodes. No verifier budget is raised.

Host differential diagnostics compare the original instructions with the
lowered code for **12,096 pairs, zero differences**, including negative and
cross-word indices and both widths. Shared, escaped, unaligned and LOCK
negative fixtures all reject. Those checks are diagnostics; the two closure
executions above are the KVM evidence. The new lowering is wired into this
pilot pipeline only; broad rollout remains stopped.

## Actual guest and failure controls

The test image is the retained network-enabled Linux
`7.1.8-00303-g48cdc9785170`, built with GCC 13.3.0 / GNU ld 2.42. The source
revision identified by its release is
`48cdc97851709d4851015923566107d7a905c752`. Its verifier-source SHA256 is
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
The archived image config includes old project options; this test uses no
project program flag, import, argument helper, grant or native-function
substitution. Admission uses the stock verifier and ordinary syscall program
interface. This is the reported test-bed identity, not a claim to have
executed the canonical image or produced a new whole-cohort census.

Both guests use this same image, four vCPUs and 3,072 MiB. Both report status
zero; the host terminates each after its completion marker. The selected
canonical layouts are self-contained fixtures in both arms, not accesses to
the test image's own MM objects.

The raw archive retains every relevant failed control:

- Original `btsq` was unsupported before the MC rule. Native fentry
  attributes caused an invalid BPF backend MC instruction until removed at
  their IR origin. An attempted single-thread fence form was unsupported by
  the backend and was reverted.
- With source size attributes still suppressing loop optimization, the
  stock verifier rejected unbounded stack arithmetic. Its raw rejection is
  retained; ordinary O2 resolves the constant loop in the final object.
- Full instruction logging exhausted the log buffer (`ENOSPC`). Lower log
  verbosity preserves the verifier summary without changing its rules or
  limits; raw failures remain archived.
- The canonical image has `CONFIG_NET=n`: it admits the two roots, but
  program test-run returns `ENOTSUPP`. It contributes no running count.
- An earlier oracle shutdown interleaved a printk with one case row. The
  harness rejected the incomplete comparison; the final guests wait for
  host termination after their marker and preserve all rows.

## Reproduction and evidence

```sh
python3 experiments/v-verifier/run-list-closures.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --results results/v-type-closures-repeat \
  --image .build/kernel-x86_64/arch/x86/boot/bzImage
sh experiments/v-verifier/test-mc-bit-update.sh .build/v-type-closures
```

Raw evidence: `results/v-type-closures-2d3e88d-20261006.tar.gz`, including
source/final closure graphs, original and lowered IR, object/disassembly,
source fixtures, commands, stock verifier log, both full guest logs,
per-function outcomes and failed controls. The image, config, compiler
header and image-release verifier source are retained to identify execution.
Image SHA256:
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`;
BPF object SHA256:
`d245171781eb3fe8b7a0268da94f706d62098e95a689979db64405d3ee5e17cf`.
The archive payload manifest is checked before expanded results are retired.
Archive SHA256:
`e3ac9c8e6ef0b6e90a8100d0729545f4f34ff049bd28c0ba848e53475c5fdeed`
(83 checked payload files, 39,496,616 compressed bytes).

The abandoned substitution experiment is compressed separately in
`results/v-container-closure-2d3e88d-20261006.tar.gz` (SHA256
`70fa3db7b6c7be7e1ccd771675006c6c46aec05fd7e2e94e1a2adf914c84d879`).
Its results do not count as closure evidence.

**End counts: 2 compiled / 2 accepted / 2 running; classes (a)/(b)/(c)
0/0/0; 768 paired cases / zero differences.** This is the complete tested
predicate selection, not a whole-cohort gain or a container-of proof.
