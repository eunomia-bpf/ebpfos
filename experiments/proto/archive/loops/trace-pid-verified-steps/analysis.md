# PID lookup measurement, 2026-10-13

WK `20261013T140427Z` records a compiled, rejected `trace_pid_list_is_set` on
841 overlapping BusyBox paths. The existing leading/next-layer experiments
are reused; 588 prototype READMEs were checked before choosing this distinct
lookup. Its question is preserving index calculation and tentative Boolean
results across the two source sequence retries.

The actual canonical LLVM 18.1.3 function is extracted in place using WK's
existing `184705Z` linker. Compressed preflight evidence retains the command,
exit status, selected graph, source layout report and reduced leaf. The source
list is 2,112 bytes with its 256-pointer array at byte 40. The existing frozen
compiler plugin lowers five PAUSE/barrier/bit-test instructions (`unmapped=0`);
no instruction lifting, KOperation or native-set entry is added. The original
native object retains the source assembly. Only its observed clone uses the
same existing memory-bit-test lowering as BPF, so reads can be recorded.

Separate four-vCPU, 1-GiB KVM guests boot Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0/binutils 2.42, image SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
BPF uses LLVM 18.1.3/BPF v3 and unchanged stock verifier/JIT semantics and limits
on that diagnostic image. Actual QEMU 8.2.2 commands, serial output, versions,
source snapshots, objects and full verifier logs remain compressed under
`results/proto-trace-pid-20261013-02/`. WK's selected L1 image is different;
this is no unmodified-upstream-image or original WK admission claim.

The unsplit diagnostic fails its independently checked body with an infinite
loop at instruction 39 after 202 processed instructions. The single-step and
group pass independent named checks at 1,771/1,838 processed instructions,
81/88 total states and 67/74 peak states, with the limit fixed at 1,000,000.
Objects have 471/534 instruction slots and 2,193/2,478 reported entry JIT bytes.
The 115,840-byte map includes fixture objects and tracing. The unchanged
160-byte state record/fourteen cells is a static cost, not a timing result.

Each native history executes the original function on stable initial/final
objects and runs an observed clone under the finite writer schedule. Its
1,594 observed histories and 3,188 stable original calls pass the independent
expected-result/read model; 1,188 before/after results differ. Both BPF forms
match all 3,188 completed comparisons and 124,124 ordered reads, including
pending trace prefixes, final source bytes and complete writer-control state.
`extract.py` independently parses each read history into counter polling,
upper/lower lookup, bit test and sequence validation. The 4,238 failed outer
validations and 31,232 odd inner reads reproduce every single-step phase.
Grouped entries yield 1,952 pending returns, with a maximum eight per history;
single steps yield 35,470 pending returns, maximum 135. No pending result leaks.

The source histories exercise both changing-true-to-false paths and the
reverse: a missing upper or lower pointer must reset the tentative result,
and a new pointer must be reread at the saved PID indices. The separate
permanently odd BPF control returns pending through 64 entries and reads
65/1,025 counters without publishing a result. The original function is not
called on that nonterminating input. This checks finite observation windows,
not eventual source termination. Scripted writes do not prove concurrent
writer synchronization, live object lifetime or Linux-wide reader contracts.

Attempt `-01/` fails the C fixture build before KVM: the shared header omitted
`stdbool.h`, and the copied reader still named the preceding clock fixture's
fields. Both setup issues are repaired before completed `-02/`; its raw
compiler failure and frozen sources remain separate. All executed C/C++ files
match the final prototype. The README names exact source edges, saved values
and destinations for U. Original WK admission gain is zero; typed live inputs
and compiled re-entry remain product obligations. No full-image batch or
canonical IR/BTF/image copy is made; CSV extracts each stay below 1 MB.
