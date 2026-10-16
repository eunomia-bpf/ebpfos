# Current-body admission, fixed outcomes and native restoration

All eight KVM guests complete 320 fixed jobs with zero controller errors and
matching fixed output. Sixty-four memory jobs perform 12,800,000 timed
protection pairs (25,600,000 timed mprotect calls), check data, and each run
one fork/COW check plus untimed parent/child follow-ups. All 8 entry-byte
comparisons match the compiled target or restored native bytes.
[Controls](current-state-controls.csv), [completions](current-state-completions.csv),
[checks](current-state-checks.csv).

The four compiled guests each reject a faulty real replacement with EACCES
and `invalid mem access 'scalar'`, before the first publication. They also
refuse an invalid entry descriptor and an invalid memory fixture. These four
real-body refusals are cold admission tests: they do not add an active-update
failure test. Prior active-refusal evidence retains its stated scope.
The original/revised full-source bodies pass with 220/279 processed verifier
instructions, unchanged million-instruction limit, and 508/720 root JIT bytes.
[Admissions](current-state-admissions.csv).

Restoring native code and matching these bounded application outcomes does
not prove complete semantics or restore arbitrary state. Earlier late-limit
ENOMEM after code rollback remains a counterexample to automatic state
recovery. No new recovery mechanism is introduced.

One extraction attempt starts before the last guest exports its summary and
raises FileNotFoundError. Its receipt remains under the raw run. Extraction
succeeds after that same guest completes; no KVM guest is rerun for the reader.

Raw: `results/ev-eval-20261016-18/`. Eight serial KVM guests use the same retained Linux 7.1.8 #6 image, four vCPUs/2 GiB and actual TSC readbacks. Clang/LLD18.1.3 builds the kernel code; GCC13.3.0 builds the C workload. The inherited 2,048-subprogram cap (upstream 256) and million-instruction limit are unchanged. This is partial native Linux with one compiled memory entry, not a whole eBPF kernel. No verifier semantics, budget, JIT or write authority changes.
