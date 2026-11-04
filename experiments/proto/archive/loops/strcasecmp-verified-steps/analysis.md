# NUL-terminated case-comparison result

Raw: `results/proto-strcasecmp-verified-steps-20261012-01/` and `-02/`.
Both separate KVM controllers in `-02` return zero. Frozen sources and the
shared C++ cut, selected IR, objects, disassembly, stack sizes, complete
native/JIT read streams, verifier logs, commands and serial output remain
compressed. The first attempt fails before compilation: WK's prepared module
is absent and `llvm-extract` returns 1. Its failed read is retained; no guest
runs from that input. The executed recipe instead selects `strcasecmp` and
the real `_ctype` initializer from
`/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc` in place.
This is a new selected-input comparison, not recovery of the removed module
or a compiler-wide delta against WK's prepared pipeline.

The [priority CSV](../../../../../archive/experiments/proto/archive/loops/integer-parser-verified-steps/priority.csv) ranks this
root fifteenth: WK `175901`, load ID 20747, loop-bound rejection, 12,264
overlapping compiled callers. Other blockers remain in their closures, so
this predicts no isolated admission gain. The earlier
[bounded case comparison](../../../../../archive/experiments/proto/archive/loops/strncasecmp-verified-steps/README.md) reads table
entries only for unequal nonzero bytes and can stop at its length bound.
This source always reads string A, table A, string B, table B, folds both
bytes, and stops only on folded inequality or folded NUL. That terminating
read order and full result were unmeasured for this root.

Native exposes the actual original leaf under a separate name. A second
clone observes its four byte-load sites after clearing inherited effect
attributes. There are no real callees or assembly instructions to lower.
For BPF, the two string loads use the diagnostic nofault helper; the table
loads retain the actual 256-byte constant initializer and typed map access.
Observation classifies loads by their underlying table object, preserving
their source order. It adds no source early exit or comparison algorithm.

The reused C++ cut redirects the actual self-loop backedge to pending and
resumes at that header. Six adapter slots and ten conservative spills use
sixteen eight-byte slots: 128 bytes. The primitive has no remaining loop;
the group makes up to sixteen finite calls and stops on completion. There
is no string length cap, count mask or verifier change. Step and nofault
reader use eight stack bytes each; recorder, entry and group use zero.

| Calls per entry | Loaded BPF slots / JIT bytes | Processed / states | Pending | Test-run calls | String / table reads |
|---:|---:|---:|---:|---:|---:|
| 1 | 155 / 802 | 268 / 18 | 106,323 | 112,053 | 216,466 / 216,466 |
| 16 | 218 / 1,087 | 331 / 26 | 6,432 | 12,162 | 216,466 / 216,466 |

Unsplit rejects with -EINVAL (`-22`), `infinite loop detected at insn 92`,
188 processed instructions and fourteen states. Failed-load code sizes are
unavailable and recorded as zero; construction uses a 48-byte record.
Both accepted logs independently verify `strcasecmp_step`; the sixteen-call
log also independently verifies `parser_group_16`. Readers/recorders are
static and checked in their callers. Every processed-instruction limit is
1,000,000. Work includes the entry and diagnostic reads; the mutable fixture
map occupies 17,040 bytes, alongside the classification table map.

All 1,910 original native results agree with the independent unsigned-byte
folding model and observation clone. Every JIT completion matches the complete
signed result, not just its sign; results span -255 through 255. All four
read kinds, indices and full byte values match. The extractor compares both
complete JIT binary streams byte-for-byte with native and checks every
iteration's A/table-A/B/table-B order. `classification.csv` retains all 256
observed table bytes. Totals: 3,820 completions, 432,932 string reads,
432,932 table reads and 124,215 test-run calls. Inputs stay unchanged,
completed/invalid phases behave as expected and every error column is zero.
A sentinel checks that the result cell stays untouched through all 112,755
pending returns. The source answer is stored only on completion.

Inputs cover every byte, equal and case-paired strings, prefixes, mismatches
at first/middle/last positions, embedded terminators and seeded binary strings.
Three 8,191-byte equal pairs each make 32,768 reads, including both table
reads for their final NULs. Empty versus `"A"` yields -97 after four reads;
later bytes after an embedded NUL stay unread and unchanged. The 64-event
buffer is drained between entries; its bound protects diagnostics without
limiting source progress. No overflow or nofault read fails.

LLVM/Clang 18.1.3, BPF v3, QEMU 8.2.2, KVM/four CPUs/1 GiB. Both guests
run Linux 7.1.8 `b809cfaaf37b-dirty` #63, GCC 13.3.0, built October 3.
Commands retain the actual diagnostic stock-verifier image path/hash:
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, SHA-256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
This differs from WK's current L1 context. Native runs the extracted leaf in
userspace in its separate Linux guest, not live kernel string callers.

Finite comparisons are not an all-input proof. Encoded string addresses and
nofault reads leave original pointer extent, type, lifetime and fault behavior
open; concurrent mutation and context retention are untested. Userspace
test-run resumes here; a compiled same-CPU runtime remains open. There is no
timing, product change or whole-image admission result. The constructed recipe's
first build and both guests pass without timeout, with the shared constructor's
existing unused-entry return warning. The missing-input recurrence updates
the existing [lesson](../../../../../archive/lessons/canonical-inputs-tmp.md).
Expanded work is removed only after analysis/CSVs are pushed and compressed
archives checked. Next unmeasured ranked root: `__lookup_mnt` (12,263 callers).
