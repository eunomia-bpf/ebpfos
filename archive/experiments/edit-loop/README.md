`tree_steps.sh` preserves the original per-target make loop byte-for-byte
from `e005cf3c4c`. The current path is a compatibility delegate to the one
shared pipeline entry. It no longer owns a target loop or forwards a second
copy of the make variables.

Queued runs use pipeline_run.sh -> step_profile record -> one orchestration
make graph. Kbuild and the memory-bounded unit make retain their own parallel
producers. Stage streams/times and CPU/memory records remain under the job's
OUT; make's own diagnostic stream is also retained in make.log. Archived
code is a historical record, not an alternative build entry.
