# Coarse clock retry result

Raw: `results/proto-coarse-clock-verified-steps-20261012-01/`.
Both separate KVM controllers return zero. Compressed evidence includes
frozen sources and the shared C++ cut, selected IR, assembly plugin, objects,
disassembly, stack sizes, native access streams, complete verifier logs,
guest commands and serial output. LLVM/Clang 18.1.3, BPF v3, QEMU 8.2.2,
KVM/four CPUs/1 GiB. Both guests run Linux 7.1.8
`b809cfaaf37b-dirty` #63, GCC 13.3.0, built October 3. Commands identify
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` and its SHA-256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Admission uses that diagnostic image's stock verifier, distinct from WK's
current L1 context. Native execution runs the extracted Linux leaf in
userspace in a separate Linux guest, not the live kernel clock.

The fixed [priority CSV](../integer-parser-verified-steps/priority.csv) ranks
`ktime_get_coarse_real_ts64_mg` thirteenth: WK `175901`, load ID 6452,
loop-bound rejection, 12,265 overlapping compiled callers. Other blockers
remain in those closures; that count predicts no isolated admission gain.
Rank twelve's mask loop already has admission and execution measurements in
[core-mask-unfold](../../../../../../experiments/proto/archive/loops/core-mask-unfold/README.md). This unmeasured reader adds
nested retries, a sample taken before both loops and writes before validation.

Both forms start with the same named extraction from
`.build/wk-whole-kernel/20261011T235356Z/prepared/linked.bc`; there are no
real callees. Native construction retains the original loads, branches,
stores and assembly, rebases its two globals to private clock storage and
removes the kernel profiler entry attribute. A second clone observes every
global load and timestamp access. For BPF, the existing frozen WK LLVM MC
assembly pass reports `changed=4 unmapped=0`. It preserves compiler memory
barriers and lowers the decoded PAUSE spin hint to a side-effect compiler
barrier. Native retains PAUSE. This measures source data effects, not spin
timing or concurrent ordering; no assembly text matcher is introduced.

The source reads `mg_floor` once before either retry loop. It waits for an
even sequence, writes coarse seconds and nanoseconds, reads the real-time
offset, then validates the sequence. Changed sequences retry without
resampling the floor. On completion it compares coarse time with the saved
floor plus the accepted offset and normalizes a later signed timestamp.
The C++ cut redirects both actual loop backedges to pending, carrying six
adapter slots and thirteen conservative spills. Two typed record-relative
timestamp cells bring the record from 152 to 168 bytes. The primitive has
no remaining loop; a group makes up to sixteen finite calls. There is no
source retry or odd-sequence cap. Step, group, entry and event recorder use
zero stack bytes; the nofault reader uses eight.

| Calls per entry | Loaded BPF slots / JIT bytes | Processed / states | Pending | Test-run calls | Source events |
|---:|---:|---:|---:|---:|---:|
| 1 | 300 / 1,660 | 436 / 37 | 38,244 | 39,126 | 45,330 |
| 16 | 363 / 1,945 | 501 / 46 | 2,382 | 3,264 | 45,330 |

Unsplit returns -EINVAL (`-22`): `infinite loop detected at insn 17`,
112 processed instructions and eleven states. Failed-load code sizes are
unavailable and recorded as zero; its constructed record is 64 bytes.
Both accepted logs independently verify `clock_step`, `probe_read` and
`probe_event`; the sixteen-call log also verifies `parser_group_16`.
Every processed-instruction limit is 1,000,000. Work includes the entry and
diagnostic reader/writer. This selected recipe is not a compiler-wide delta
against WK's pipeline.

The private writer changes storage at prescribed source read boundaries.
There are 174 stable cases and 120 staged cases, covering negative seconds,
the coarse saturation boundary, signed floor/offset wrap, equal and adjacent
timestamps, zero to 257 odd-sequence reads per attempt, zero to sixteen
failed validations, sequence wrap through zero and floor advancement after
the initial sample. An independent model uses signed wide arithmetic and
quotient/remainder normalization. All 294 native observation calls match it.
The uninstrumented original is then run on each final stable timekeeper
snapshot twice: once with the old sampled floor restored, once with the
updated floor. All 588 controls match their respective models; sixty fresh
calls differ from the saved-floor result. The original did not execute the
staged concurrent history. Those histories compare the observation clone
with BPF, while stable controls check original source arithmetic separately.

All 588 JIT completions match the observation clone, including every
offset, width, value and read/write flag. At every returned step, the
controller checks the full event prefix and current timestamp cells against
the native prefix. All final input and writer-control arrays match too.
Totals: 85,680 global reads, 1,176 output reads and 3,804 output writes;
90,660 source events across 42,390 test-run calls. The CSV column `reads`
counts all these events, including writes. All 40,626 pending returns
preserve the expected prefix; 33,666 already have timestamp writes.
Completed and invalid phases leave storage unchanged. Every error column
is zero. Each call samples the floor exactly once; the largest trace has
4,491 events.

`layout.csv` records offsets recovered from the extracted LLVM loads.
The source timekeeper allocation is 640 bytes, placed at offset 64 in
2,048 bytes of private input. The shared fixture uses a 199,808-byte map,
mostly diagnostic event storage. Its 8,192-event bound protects observation
storage and does not cap source execution; no overflow or nofault read fails.
Encoded global addresses and private timestamp cells do not establish typed
live-clock access, source caller write authority or object lifetimes. Staged
writers do not test SMP seqlock ordering or real writer publication. Returning
to userspace test-run does not establish context preservation or a compiled
same-CPU re-entry runtime. Finite comparisons are not an all-input proof.
No timing, product edit or whole-image admission is claimed.

One executed attempt succeeds, with no timeout or unexpected failure. The
shared constructor's renamed unused parser entry emits its existing host
return-value warning. Expanded work may be removed only after this analysis
and the CSVs are pushed and the compressed archive checked.
Next unmeasured ranked root: `pcpu_chunk_refresh_hint` (12,264 overlapping
compiled callers).
