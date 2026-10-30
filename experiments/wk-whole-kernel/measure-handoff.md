# MEASURE handoff to WK

The [completed saved-result comparison](../measure/counting/analysis.md)
joins the old 1,997 checked bindings to EXTRACT's component and W2 outcomes.
Its CSVs are diagnostics; no compile or KVM census was repeated.

WK owns the pipeline side of the difference: source populations differ
(20,965 originals versus 22,678 component members), the old report is a union
of restored cuts, and the component report assigns the weakest copy. Four
old framework names are absent from the component catalog. The recorded
`sys_ni_syscall`/`compat_sys_epoll_pwait` selection explains the 105/104 W2/census
difference. Source preparation also records real-storage, inline-assembly,
backend and unresolved-import causes; P/COMPILE2 receive the compiler note.

Start the context investigation with the 5,757 affected members, including
normal failures nested below trusted-load failures. The join preserves all
of them. U/VERIFY2/VERIFY3 receive the verifier side, but distinguishing a
tracing-entry packaging contract from an original-body failure also needs
WK's input. Do not treat all context labels as missing body-proof capability.
No new mechanism or admission rule is supplied by MEASURE.

The original C inventory has 20,965 definitions and all join to current WK
compile receipts by IR name; the current source-functions table has 21,139
rows, including generated helpers. Using the latter as a C-definition count
would enlarge the denominator by 174. AOTALL/AOTBISECT already report a
winning-definition mismatch for bpf_prog_test_run_syscall; a same-name join
cannot repair that cause or establish source equivalence.

Neither source-table total is the M1 denominator. M1 identifies C origins in the configured ELF debug records and excludes assembly and compiler aliases. Definitions newly present in that native image but absent from the retained compile need a producer mapping or a new compile; no guessed local-name suffix mapping is supplied.

The first AOT measurement attempt failed Kbuild modpost on 103 init-lifetime
references (experiments/measure/2026-10-29/link-classes.csv). Every recorded
caller/reference is new or changed relative to the retained native object.
AOTALL has the placement class; no KVM was launched and running totals stay
unknown. The baseline ELF also has C symbols without current compile receipts,
and source-origin disagreements are preserved as unknown compilation rather
than matched by name. The per-definition compiler_cause column identifies
those pipeline gaps. The retained native source snapshot has no .git directory;
no clean commit identity or same-source compiler delta is asserted.
