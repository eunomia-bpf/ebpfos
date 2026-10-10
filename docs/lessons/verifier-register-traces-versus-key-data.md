# Register assignments were mistaken for result fields

The October 10 data reader initially selected every log line containing
`=`. A verifier's instruction/register trace contains many such lines, so
the CSVs for `results/p-asm-lifter-20261003.tar.gz` totalled about 211 MB.
Splitting that trace into files below 1 MB did not make it small key data.
It preserved too much raw log output and obscured the useful observations.

The reader now selects named results, verdicts, counts, timings, compiler and
image observations, and failure reasons. It excludes numbered instruction
and register-state lines, LLVM IR dumps and kernel command-line text from
result selection. Existing CSVs can be reduced using their member and line
coordinates without pretending that an already removed raw archive was read
again. A per-function failure or verdict is retained; the supporting full
verifier trace belongs in compressed raw storage.

The distinction affects reporting and storage, not verifier semantics or
admission. Diagnostic register states are useful while fixing a rejection;
the committed historical extract needs the observed reason and outcome,
with the original experiment's scope. The implementation is
[results-records.py](../../scripts/results-records.py). The evidence/storage
rule remains in [AGENTS.md](../../AGENTS.md); LS owns the lesson index.

A later raw-console spot check found that excluding every numbered line was too broad. In `results/r-byval-scalar-20261004.tar.gz`, console lines 906–907 say `31: <invalid BPF map reference>` and that `.data..ro_after` was referenced but not created. The failed load was present in the earlier extract, but these two diagnostics were absent. They were recovered from the retained archive in its adjacent diagnostics CSV before cleanup. The trace filter now recognizes numbered instruction encodings, preserving numbered failure text. This is a map-creation failure in the named attempt; its experiment name does not establish a by-value calling-convention failure. Older retained records are reread; there is no new guest execution.
