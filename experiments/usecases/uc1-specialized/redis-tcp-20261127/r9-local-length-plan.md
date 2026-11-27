# Ninth source version: carry existing capacity facts in local lengths

Separate ordinary control logs in1963 attribute the r8 receive failure to
map-end byte access and the send failure to an unbounded R5 offset. The
verbose traces remain incomplete, so no precise terminal PC is claimed.

R9 reads each persistent input/output length once, applies the existing
capacity predicate to that local, and carries it through append, framing
and compaction. The map field is updated after append and after compaction;
all this work already holds the same shared mutex. The stored key length
is likewise read once for its existing bound and copy. No capacity predicate,
callee premise, map declaration, publication rule or verifier budget is
added. Exact command-word comparison uses literal length rather than
indexing the literal with parsed request length; its accepted words stay
identical. Native receive-return bounds and the full map-lifetime/site
obligations remain unproven. This does not assert that r9 will load.

Compile one changed component through prepare.py, then run the existing
ordinary/site report once on those objects. Reuse the existing host framing
diagnostic with ASan/UBSan. No Redis entry or timed run before admission.

Producer1964 completed0/three roots. Protocol compile1965/run1967 completed0
with ASan/UBSan. Ordinary/site report1966 completed0 as a diagnostic:
receive-13 map-end22640/83558 processed; send-13 unbounded R4/58625;
close verified2755. All changed site reports reject; no publication or timing.
Local lengths alone did not resolve the reported memory accesses.
