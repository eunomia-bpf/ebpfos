# W1 series delta on the frozen source (RQ2)

The candidate-only typedef repair removes the original fop_flags_t stop:
1429 compiles655 of1293 roots;619 producer errors and19 absent source
identities remain. Full-head input files also imported unrelated later
baseline APIs, such as FD_FAILFS_ROOT and bpf_mount_opts.xa_cache.

The next port uses the series merge base89a312991dc6e638a36adc43ccb91dbc25504c04,
head d92c3d7e9857cdb53fd59d527bd345d50e77335b and the actual frozen c642
source. Existing source-input preparation performs parallel three-way
changed-file merges. No checkout, kernel source or image is changed.
Base1454 reads129 existing files; its two404 responses correspond to the
series-added d_path.h and rculist_bl_nulls.h, also absent in the image.
Their exact head inputs are retained as additions, not compiler stubs.

|Port observation|Files|
|---|---:|
|Clean three-way merges preserving image changes|115|
|Series-added headers|2|
|Conflicted merges, all retained|14|

The14 conflicts are named in files.csv, including dcache(30 conflict
regions),namei(13),dcache.h(3) and dependent filesystem call sites.
Changed-inputs.zip retains every merged/conflicted candidate input and
base metadata. The earlier1456 attempt separately retains its two missing
base classifications in its own raw path;1460 handles the two actual
series additions. No conflict marker is removed mechanically or hidden.
This port is incomplete and no new Source compilation or runnable W1
component is claimed from these merges. New shared layouts and locking
protocols still need their explicit composition/lifecycle evidence.

The existing focused host node1453 passes in13.256s, including preservation
of an image-side fix across a series change, retained conflicting text,
original-source preservation, and earlier graph/quiet controls. It is a
host diagnostic, not a KVM claim. Image CC/LD/AR0/0/0; guest0. Continue the
14 update-stream producer jobs while the full W1 input port remains open.
