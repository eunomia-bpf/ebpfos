# The saved word carries bits; the caller retains the source type

The [child-status prototype](../continuation-child-status/README.md) recorded
this next question. Its option matcher used only equality with zero after
`strncmp`, so a wrong signed widening could remain invisible. This experiment
extracts the actual Linux `bpf_strncmp` caller and its real `strncmp` callee.
The source caller masks its input count to 32 bits, calls `strncmp`, then
sign-extends the returned `i32` to `i64`. No authored source caller, libc
substitute, whole-image batch or product change is involved.

Raw evidence is `results/proto-continuation-signed-result-20261012-01/` and
`results/proto-continuation-signed-result-20261012-02/`. Attempt one builds all
four objects and runs native Linux, but its fixture reference incorrectly
expects byte subtraction. Actual Linux returns only `-1`, `0` or `1`.
Original and observed native functions agree on all 2,579 inputs; the reference
fails 2,548. No BPF guest runs. The corrected reference follows the inspected
source's unsigned comparison. Attempt two runs fresh separate native and BPF
KVM guests successfully. Complete native results, reads and call tuples are
identical across attempts; every BPF function body also matches across attempts.
The failed comparison remains extracted, not relabelled as a compiler failure.

Actual identities are Clang/LLVM 18.1.3, BPF v3, native x86-64, C++ with the
libbpf C API and canonical `libbpf-current-cc0b.a`. QEMU 8.2.2 uses KVM, four
CPUs and 1 GiB. Both attempts report Linux `7.1.8-00269-gb809cfaaf37b-dirty`,
#63, GCC 13.3.0, October 3. Image SHA-256 is
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
This stock diagnostic image predates the newer typed-store and global-argument
extension image. Canonical IR and image are read in place; only the named
two-function closure is extracted. Frozen sources, selected IR, objects,
commands, full guest/verifier logs and observation streams remain compressed.
Scratch is archived and checked before removal, after push.

The compiler captures the real five-word Linux helper interface; its two unused
arguments stay zero. The child's signed 32-bit result is saved as zero-extended
bits in a 64-bit record word. Correct lowering loads that word, reconstructs
`i32`, and leaves the original caller's signed widening intact. The negative
control substitutes the stored wide word for the source's `sext` result.
This generic use-based LLVM control is restricted to signed-widening uses; it
changes no child body or observation body and does not patch BPF bytecode.
Generated child-error status restoration remains enabled in all forms.

Caller storage is 80 bytes followed by a 192-byte child record, total 272.
Independent checks cover nullable bounds 272/192, both observers and each
sixteen-call group; emitted BTF and ELF global/default visibility agree.
Correct one/sixteen forms need 382/445 processed instructions; negative forms
need 380/443. Limits remain 1,000,000. Total/peak states are 27/27 for each
single-step form and 35/35 for each group. Correct caller object text is 680
bytes versus 664 negative: reconstruction adds two BPF slots and eight JIT
bytes. Source/group steps have zero local stack; the byte reader uses eight
bytes. The fixed diagnostic map remains 21,576 bytes. No cycles or allocation
saving are measured.

Inputs span byte differences -255 through 255 after equal prefixes of 0, 1,
16, 63 or 255 bytes. These are input differences, not 511 distinct source
return values. Twenty-four count controls include zero and counts through 257,
with and without nonzero upper 32 bits. Actual source-call tuples retain the
original low-32-bit count conversion. Every native original/observation/reference
comparison agrees after repair, with 353,752 reads and 2,579 call tuples.
Both input arrays remain unchanged. Observers record both unsigned byte loads
at each index and the complete real call arguments.

All 5,158 correct comparisons preserve full results, 707,504 ordered reads and
5,158 call tuples. Each form makes 176,880 child steps, 174,301 pending. Caller
pending counts are 174,301 single versus 9,889 grouped; the longest call yields
255 versus 15 times. The pending result sentinel remains intact. Completed
and invalid parent re-entry checks pass. Status is returned through the
32-bit test-run field; the source result is read separately as a full 64-bit
map word.

All 10,316 low words and complete read/call streams match native. Saved child
words contain the expected low 32-bit callee result. Negative forms nevertheless
have 2,558 full-word mismatches, including
negative returns after long suspension. They turn native -1, all 64 bits set,
into 4,294,967,295. Their 2,600 nonnegative cases agree. These measured wrong
results are separate from zero unexpected controller errors. The
[full-width observation lesson](../../../../../archive/lessons/test-run-return-width.md)
and [fixture-reference lesson](../../../../../archive/lessons/workload-oracle-boundaries.md)
retain both findings.

This covers all three values this callee returns, not arbitrary signed 32-bit
results. Diagnostic reads still use `bpf_probe_read_kernel`; native code invokes
resumes. Typed direct string access, lifetime, source faults, CPU/context
retention and a fully compiled runtime remain open. Stock admission establishes
memory safety under these fixture contracts, not faithful source widening.
