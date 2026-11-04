# One source store survives the call; completed re-entry must preserve it

The [signed-result prototype](../continuation-signed-result/README.md) recorded
this next question. Earlier migration replay tests used authored field-copy
state; this test keeps a real Linux callee's output store and ordinary caller.
Only `_parse_integer` and `_parse_integer_limit` are extracted from canonical
IR. The caller passes the source's `INT_MAX` limit. The callee has one 64-bit
store through its write-only output argument after its parse loop. Neither
source arithmetic nor limit is replaced. No whole-image run or product change.

Raw is `results/proto-continuation-output-store-20261012-01/` and
`results/proto-continuation-output-store-20261012-02/`. Both attempts build and
complete separate native and BPF KVM guests, with zero execution errors.
Attempt one renames the generated groups after emitting debug descriptions:
ELF names are distinct, but both BTF names remain `parser_group_16`. Both groups
receive independent checks with their actual bounds; the report rejects the
ambiguous names. Assigning names before description emission repairs that
metadata. Attempt two retains identical function bodies, every case/re-entry
row and all complete observation streams. Its first extraction then fails
because a loop variable shadows parsed command arguments. The corrected
report reads the same raw evidence, without another guest. Both report errors
and their sources remain compressed. The inherited unused-main compiler
warning and nonfatal libbpf diagnostics are also retained.

Actual identities: Clang/LLVM 18.1.3, BPF v3, native x86-64, C++ with the libbpf
C API and canonical `libbpf-current-cc0b.a`. QEMU 8.2.2 uses KVM, four CPUs and
1 GiB. Both guests in each attempt report Linux `7.1.8-00269-gb809cfaaf37b-dirty`,
#63, GCC 13.3.0, October 3. Image SHA-256 is
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
This stock diagnostic image predates the newer typed-store/global-argument
extension image. Canonical whole IR and image are read in place. Frozen
sources, selected IR, objects, commands, complete guest/verifier logs and
read/store/call streams remain compressed; scratch is archived and checked
before removal, after push.

The compiler finds the callee's write-only pointer argument and its actual
64-bit store. It forwards that pointer as a second physical argument through
caller, child and groups. No saved integer is reconstructed as the write
address. BTF describes a mutable eight-byte output object; generated guards
check nullable record/output arguments before entering source code. The real
store executes directly through that bounded pointer. Its following observer
reads the actual output and records the total source reads completed so far.
Native Linux runs separately; an observation clone retains the same store
and logs the same sequence. The original native result/output and an independent
unsigned parse reference agree on all inputs.

This callee has four source arguments. The fourth uses reserved record word 6;
spills start at word 7, preserving the original 2,147,483,647 source limit.
Output is passed directly, without storing its address in the scalar header.
Caller storage is 72 bytes, child storage 272 bytes at offset 72, total 344.
Independent caller/child checks use record bounds 344/272 and a separate
eight-byte output bound. The two sixteen-step groups and all observers also
verify independently. Output lifetime is the fixture map's loaded lifetime,
not a general kernel-reference proof.

Correct one/sixteen forms need 509/667 processed instructions and 27/45
peak states. Negative forms need 531/689 and 29/47. Limits remain 1,000,000.
Sizes are in the README and CSV; removing child completion makes code smaller
but increases verifier work here. Child object text is 1,272 bytes correct
versus 1,224 negative; all parent and observer bodies are identical within pairs.
The diagnostic map is 11,816 bytes, with a separate output word and neighboring
sentinels. Source/group functions have zero local stack. No cycle result or
allocation saving is measured.

The 624 inputs cover bases 2/8/10/16, empty and invalid prefixes, mixed-case
hex, all 256 byte values, 255-digit parses and eleven overflow cases. Native
execution records 3,853 reads, 624 stores and 624 source-call tuples. All
2,496 initial BPF completions match results, output words, ordered reads,
store events and call tuples. Pending output/result sentinels remain intact;
inputs and neighboring output words never change. Correct forms preserve
1,248 complete histories: 7,706 reads, 1,248 source stores and 1,248 call tuples.
Caller pending totals are 3,229 single versus 161 grouped; maxima are 255/15.

After completion, a diagnostic entry resumes the existing child three times,
then resumes the parent three times. No new ordinary Linux call is requested
and no child record is initialized. Correct resumes return complete with no
memory changes: 7,488 child/parent resumes total. The original parent itself
does not issue these direct completed-child calls; that contract is exercised
by the diagnostic entry.

The negative compiler maps the child's completed phase back to its original
capture block. Each completed-child resume then reparses and repeats the real
store. It adds 3,744 stores and 23,118 reads across 1,248 cases. Each write has
the same output value; all 2,496 final numeric results and output values still
match native. Store events show successive writes after one, two, three and
four complete read sequences. Parent completion guards remain correct.
These are expected compiler-control failures, separately counted from zero
unexpected errors. They show why final snapshots do not establish one-time
source effects; they do not show simultaneous re-entry or crash recovery.

Input reads still use diagnostic `bpf_probe_read_kernel`, while the output
store is a direct verified memory store. Typed direct input access, source
faults, input/output aliasing, CPU/context retention, concurrency and a fully
compiled runtime remain open. The existing
[replayed-effects lesson](../../../../../archive/lessons/migration-continuation-replay.md)
and [symbol/description lesson](../../../../../archive/lessons/compiler-subprogram-symbols.md)
retain these measured examples.
