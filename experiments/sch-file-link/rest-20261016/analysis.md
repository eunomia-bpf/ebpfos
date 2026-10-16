# Every remaining scheduler source file through on-demand linking

**scheduler182/827 linked in place (+23);223 functions active together.**
Core74/331, fair15/87, rt5/42 and deadline15/76 are retained. The other19
files are all covered by [per-file counts](files.csv); [all827 originals](functions.csv)
retain their actual preparation and load failures. No source file is complete.

Raw: `results/sch-rest-20261016-01/`. Each remaining source file is prepared
separately, in descending member count:291 originals,231 compiled/unlinked
preparations and80 emitted candidates. [All19 preparations](preparations.csv).
Native or compiled callers are bound by the existing RT mechanism as each
ready set arrives; no whole-image batch, whole-module load barrier, kernel
rebuild, new native interface or verifier change is introduced. Typed storage,
checked dispatch, original caller ABIs, write authority and lifetime checks
remain. Borrowed RT compiler tools continue their independently committed
provider work, so this switch is not a causal comparison of a single rule.

Three owned four-vCPU/2GB KVM arms run separate native Linux, positive
activation and forced workload failure. Each compiled arm checks all80 new
candidates, rejects57 and adds23 in9 successful arrival waves after the
200-entry baseline. Both restore223 with zero controller/cold-link errors.
[Arms](arms.csv). All13,696 entry-byte observations match, including restored
native prefixes; [compact counts](entry-bytes.csv), individual values retained
in raw KVM output. Positive36 and forced32 complete workload blocks match
the native arm's2; positive has2 final-cohort blocks. The259-byte forced
partial tail gets no complete-block credit. [Workload](workload.csv).
Individual source hits, return/state differentials and per-call timing are
unmeasured. Linking still adds one direct entry JMP.

The actual guest is Linux7.1.8, built with Ubuntu Clang/LLD18.1.3; source
compiler tools use LLVM18.1.3/BPFv4. The borrowed image's historical2,048
subprogram setting remains unchanged and does not establish an upstream256
image. Raw version, command and image readbacks accompany each arm.

WK retired its loose units and compiler build during this work. The initial
syscalls.c reader correctly reports a missing file, with no compiler verdict.
The file runner now reads the producer's same-run module/admitted source
archives by function and ID; a truly missing input stays explicit while other
roots continue. [234 actual core inputs](archive-fallback.csv) reproduce every
previous byte from the retained module archive. Two compiler binaries are
recovered byte-identically from the experiment cache, [recovery](compiler-recovery.csv).
No canonical IR/BTF/image is copied, compiler rebuilt or verifier result
invented. Initial failure and recovery commands remain in raw.

The new23 roots include eleven completion functions, four idle functions,
two wait-queue functions and six other scheduler functions, including
`account_process_tick`; exact names are marked in functions.csv. P/SC retain
unavailable APIs, full type comparisons and dispatch target membership; U/V
retain nominal pointer, write/lifetime, container and bounded-offset failures.
[Cause-first preparation and loader tails](preparation-causes.csv).

`current-functions.json.gz` is the223-entry RT handoff. `artifacts/` retains
the23 new ELF/field-table/final-IR triples; `inputs.zip` retains all231 replay
inputs and80 emitted products. Completed build scratch retires after this
analysis and its extracts are pushed.
