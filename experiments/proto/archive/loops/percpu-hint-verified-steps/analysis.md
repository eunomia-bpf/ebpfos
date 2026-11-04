# Allocator metadata scan result

Raw: `results/proto-percpu-hint-verified-steps-20261012-01/` through `-04/`.
Compressed evidence retains frozen sources and the shared C++ cut, selected
IR, assembly/bit-count plugins, objects, disassembly, stack sizes, native
access streams, complete verifier logs, guest commands and serial output.

The [priority CSV](../../../../../archive/experiments/proto/archive/loops/integer-parser-verified-steps/priority.csv) ranks
`pcpu_chunk_refresh_hint` fourteenth: WK `175901`, load ID 11683,
loop-bound rejection, 12,264 overlapping compiled callers. Other blockers
remain in those closures; this predicts no isolated admission gain. Existing
prototype READMEs contain no measured answer for this root.

Both forms start with the same recursive extraction from
`.build/wk-whole-kernel/20261011T235356Z/prepared/linked.bc`, retaining the
actual `pcpu_block_update` and `pcpu_next_md_free_region` bodies. Native
retains the original closure's loads, stores, branches and assembly, removes
kernel profiler entry attributes, and exposes C wrappers preserving internal
calling conventions. A separate observation copy inlines the real helpers
with LLVM, promotes their temporary integers and records every remaining
source memory access. BPF uses the same inlining and promotion.

The frozen WK assembly pass decodes two TZCNT instructions with LLVM MC
(`changed=2 unmapped=0`). The existing portable trailing-zero pass reports
two lowerings. Native retains TZCNT; BPF uses shift/select arithmetic,
including its defined zero result. There is no assembly text matcher or
handwritten replacement scan.

The source promotes a prior scan hint or clears the contiguous hint and
starts at the first free bit. Its helper walks block summaries, joining a
right-hand free region through completely free blocks and the next left-hand
region. Updates choose a better aligned start when largest regions tie.
Inlining exposes three loops: the outer update loop and two copies of the
block-walk helper. The unchanged generic cut redirects all three backedges
to pending. Six adapter slots and 84 conservative spills use 720 bytes;
no backedge remains. The group makes up to sixteen finite calls, stopping
on completion. No source count or verifier budget changes. Step stack: eight
bytes; reader, writer, recorder, entry and group: zero.

`layout.csv` records the extracted LLVM layout: 128-byte chunk, metadata
at byte 20, array pointer at 80, page count at 108, 32-byte block summaries.
The private array starts at byte 256. There are 360 fixed cases over twelve
block counts (zero through 512), ten patterns and three entry choices,
plus 120 seeded cases. Choices are full scan, no scan hint, and promotion of
the earliest known free region. Patterns cover allocated/free blocks,
alternating blocks, interior runs, separate left/right runs, cross-block
runs and alignment ties. An independent free-bit model supplies block
summaries and checks the final largest region and aligned start. The Linux
root reads summaries, not that independent bitmap.

Native runs the original closure and observation copy on separate identical
allocations. All input bytes, including every metadata field and surrounding
storage, match; all model checks pass. Addresses become trace offsets and
pointer values become private address codes. BPF uses encoded addresses in
that same private input. Diagnostic adapters bound reads to the allocation
and four-byte writes to the chunk metadata. These checks supply the fixture's
memory contract, not a product lowering or write-authority proof; they impose
no source iteration limit. At every returned step, the controller checks the
full native access prefix, reconstructs its writes and compares all current
input bytes. It also checks final bytes and completed/invalid phases.

| Calls per entry | Loaded BPF slots / JIT bytes | Processed / states | Pending | Test-run calls | Accesses |
|---:|---:|---:|---:|---:|---:|
| 1 | 934 / 4,691 | 57,046 / 5,402 | 49,171 | 50,611 | 379,087 |
| 16 | 997 / 4,976 | 57,109 / 5,410 | 2,872 | 4,312 | 379,087 |

Unsplit rejects with -EINVAL (`-22`), `infinite loop detected at insn 396`,
300 processed instructions and 27 states. Failed-load sizes are unavailable
and recorded as zero; its constructed record is 48 bytes. Both returning
forms independently verify `hint_step`, `probe_read` and `probe_write`;
the group also independently verifies `parser_group_16`. The static event
recorder is checked in its callers. All limits remain 1,000,000; work totals
include diagnostic adapters. All 960 JIT completions preserve native metadata
and 758,174 accesses: 647,550 reads and 110,624 writes. Every error column is
zero. All 52,043 pending returns follow writes and preserve the memory prefix.
A write may store the value already present; this counts writes, not changed
bytes. The largest trace has 9,368 accesses.

`attempts.csv` and `failed-admission.csv` retain the failures:

- `-01`: `llc` aborts with `unimplemented opcode: 191`, return -6; the recipe
  omitted the existing portable `cttz` pass. No guest runs. Before retry,
  observation also moves before argument capture, excluding the continuation
  record load from source accesses.
- `-02`: native passes all 480 original/observed calls; libbpf relocation
  returns -ENOENT because cleanup erased the readers' `.BTF.ext` information.
  Verifier logs are empty; no JIT execution.
- `-03`: preserving C adapter descriptions repeats 480 successful native
  comparisons. The cut function and reader verify independently, but the
  writer checks one displacement and uses another for its map store. It
  rejects an unbounded minimum after 56,957 processed instructions.
- `-04`: an empty compiler identity barrier before the diagnostic writer's
  guard keeps the checked displacement as the store operand. All checks
  remain visible; no bytecode is patched. Both returning forms admit and
  execute. Native sources and the complete native object match `-03`
  byte-for-byte, so its observations are reused; no fourth native guest runs.

Duplicate earlier native checks are not added to the final 960 comparisons.
These recurrences update the existing [bit-count](../../../../../archive/lessons/bit-count-backend-reformation.md),
[function-description](../../../../../archive/lessons/unnamed-btf-function-parameters.md)
and [checked-operand](../../../../../archive/lessons/px2-guarded-count-range-lost-before-loop.md)
lessons. The shared constructor emits its existing unused-entry return warning.
All guests complete without timeout.

LLVM/Clang 18.1.3, BPF v3, QEMU 8.2.2, KVM/four CPUs/1 GiB. Native `-03`
and BPF `-04` run Linux 7.1.8 `b809cfaaf37b-dirty` #63, GCC 13.3.0,
built October 3. Commands identify the reused diagnostic stock-verifier image
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, SHA-256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
This differs from WK's current L1 context. Native runs the extracted closure
in userspace in its separate Linux guest, not live kernel allocator calls.
The selected recipe is not a compiler-wide delta against WK.

The 1,607,712-byte map is mostly diagnostics: 32,768 input bytes and 65,536
three-word access records. That buffer bound protects observation storage,
without truncating source progress; no overflow occurs. Encoded pointers
and private arrays leave original pointer types, lifetime, write authority
and live allocation extent open. Allocator locking, concurrent mutation,
interruptions and context retention are untested; userspace test-run resumes
here. A compiled same-CPU runtime remains open. Finite comparisons are not
an all-input proof. No timing, product edit or whole-image gain is claimed.
Expanded work is removed only after analysis/CSVs are pushed and compressed
archives verified. Next unmeasured ranked root: `strcasecmp` (12,264 callers).
