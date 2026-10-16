# One ordinary filesystem function through both statx routes

One `fs` function, `vfs_statx_path`, is installed at its original Linux entry;
Linux's ordinary statx callers reach verified code. It is also a member of
the fixed 1,012-function canonical BusyBox trace. Two loaded compiled copies
contain the same retained original body and alternate at one entry. This
adds no compiler admission and does not increase the older 272-entry cohort.

Four observed KVM guests, two native and two compiled, record 6,400,128 worker
calls: 6.4 million timed calls plus 128 calibration calls. Each compiled copy
receives 800,016 calls per guest; each native guest receives 1,600,032.
[Every call count](statx-calls.csv). All paired spans return success. Descriptor
and pathname routes each exercise ordinary and unique mount-ID requests on a
regular tmpfs file. Metadata checks cover type/mode, size, inode, ownership,
link count, mount ID and mount-root attribute absence. They do not cover a
mount-root file or failing vfs_getattr branch. Bad descriptor/missing pathname
checks take the normal syscall error paths; they receive no selected-entry
execution credit.

The other four guests are ordinary, with no removable span observer. Counts
are not inferred for them from timings. Both observed compiled guests attach
four observer programs and each native guest two; all recursion misses are
zero. [Observation controls](statx-observer-misses.csv). The observer filters
only named statx workers during fixed-job phase2; controller, BusyBox,
background work and setup are excluded. Raw's legacy state-map columns carry
case number in `relation` and zero in the other two columns. The reader names
route and mount-ID kind explicitly; it assigns no memory/COW meaning.

Raw: `results/ev-eval-20261016-21/`, eight real KVM guests.
[Method, exact image and limits](../overhead/statx-analysis.md).
The scope is one installed and observed filesystem function. Source-wide fs
coverage, closure and a whole verified subsystem remain unestablished.
