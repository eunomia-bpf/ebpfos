# A child error must leave the source call pending

The recorded next question in the [caller/callee prototype](../../../../../archive/experiments/proto/continuation-caller-callee/README.md)
was its unexecuted generated child-failure branch. This prototype exercises that
branch; the earlier replacement-failure tests did not translate suspended Linux
calls into separate compiler steps. No whole-image batch or product change.

Raw evidence is retained under `results/proto-continuation-child-status-20261012-01/`
and `results/proto-continuation-child-status-20261012-02/`. The first attempt
compiled all four objects, then stopped before any guest: the controller's
nested loop formatting triggered `-Wmisleading-indentation` under `-Werror`.
Explicit braces repair the controller; no compiler behavior changes in that
repair. The second attempt builds and runs both KVM guests successfully.
Frozen sources, selected IR, objects, full verifier logs, byte-read and call
streams, child-record snapshots, commands and guest logs remain compressed.
Scratch is archived and checked before removal, after publication.

Only canonical `parse_option_str` and its real `strlen`/`strncmp` bodies are
extracted by name. The canonical whole IR and image are read in place. Historical
WK selection is rank 19, 12,263 recorded compiled callers, `wk-20261011T175901Z`;
this experiment claims no additional WK admission. Actual compiler is
Clang/LLVM 18.1.3, BPF v3 and native x86-64. C++ uses the libbpf C API and
`/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a`.
QEMU 8.2.2 uses KVM, four CPUs and 1 GiB. Both guests report Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, #63, GCC 13.3.0, October 3.
Image SHA-256 is `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
This retained stock diagnostic image predates the newer typed-store and global
argument extension image. No kernel, verifier or budget change is made.

The previous generic cut translates each ordinary return into two stores:
source result to header word 5, completion phase to word 4, followed by status
`1`. Generated child-failure blocks contain status return `2`. The correct
compiler restores these blocks after cutting: remove both stores and return
status `2`. The negative compiler deliberately omits that restoration. It is an
LLVM transformation control; no bytecode patch, custom interpreter or verifier.
Child and observation function bodies are byte-identical within both pairs;
the caller body grows from 1,800 to 1,832 object bytes in the negative forms.
Both extra stores are in compiler-generated exits, not original Linux returns.

The record layout is unchanged: 240 caller bytes, 80 length-step bytes at
240 and 192 comparison-step bytes at 320, total 512. BTF and full logs independently
validate caller and child bounds 512/80/192, with global/default ELF visibility.
The sixteen-call group is also checked independently. All steps have zero local
stack; the diagnostic byte reader uses eight bytes. All four loads succeed.
Processed work is 633/704 for correct one/sixteen forms, 638/709 for their negative
controls; total/peak states 41/41, 49/49, 43/43 and 51/51. The processed limit
stays 1,000,000. Loaded sizes and JIT bytes are in the README and CSV, taken from
`bpf_prog_info`; no cycle or load-time result is measured. The fixed diagnostic
map remains 21,576 bytes and is not a measured allocation saving.

Six cases contain 64- or 128-byte option strings, long matching prefixes,
advancing list positions, failed token boundaries and byte `0xff`. Native Linux
runs the original closure and an observation clone, comparing an independent
fixture reference. All six agree, with 1,580 reads and 17 source-call tuples.
The observation clone records every source byte read and call argument without
interpreting the continuation record. Native Linux runs in its own KVM guest.

Each BPF trial waits for a pending caller at the selected real child call site.
At requested cumulative child-pending depths 16 or 32, it saves the child's
valid phase `1` and injects invalid phase `99`. Caller polling phases are derived
from the transformed control flow: length `1`, comparison `3`; caller completion
is `5`. Single-step trials hit depths exactly. Sixteen-step groups can overshoot:
comparison trials reach 16, 30, 32 or 46. These are cumulative pending counts,
not a claim that every injection is at an exact instruction or source iteration.
Actual depths and call-site identities are retained in `trials.csv`.

Three consecutive resumes per trial exercise the invalid-child exit. Correct
forms return `2` every time, leave the caller at its original polling phase and
keep its result `0xdeadbeef`. All three record copies equal the invalid-phase
snapshot byte-for-byte, for the complete affected 80- or 192-byte child record.
The caller's ordinary spill cells can change while evaluating a child status;
whole-caller byte identity is not claimed. Both arrays, source read count,
source-call stream and child initialization count remain unchanged at failure.
The full failed-entry CSV exposes all 288 results, including the negative forms.

Correct trials then restore only the child's saved phase; no caller result,
phase or spill field is repaired. All 48 finish with the native result and exact
complete ordered read/call streams: 12,640 reads and 136 normalized call tuples.
The comparison count is six source inputs reused across two sites, two depths
and two correct forms. It is finite execution evidence, not 48 distinct source
programs or a proof for arbitrary corrupt records.

Negative forms return `1`, store `2` as the source result and phase `5` on the
first failed resume. Subsequent entries remain falsely complete and do not
execute the child. All 48 resulting source values differ from native `0` or `1`.
Their observations remain exact native prefixes (3,992 reads and 80 call tuples
in total), but no source completion comparison passes. They are counted as
expected wrong completions, separately from zero unexpected controller errors.
They are not repaired or presented as successful source executions.

This is a compiler record-status failure, not a Linux source error or a hardware
memory fault. Reads still use diagnostic `bpf_probe_read_kernel`, and native
code invokes resumes. Typed direct string access, object lifetime, source fault
handling, CPU/context retention and a fully compiled runtime remain open.
The [existing result/status lesson](../../../../../archive/lessons/source-error-result-channel.md)
records this additional compiler example. Distinguishing return channels is
necessary even when the stock verifier admits all resulting code.
