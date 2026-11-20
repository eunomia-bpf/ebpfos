# pipeline_run.sh has no dry-run mode

Recorded 2026-11-20, after the 09:39 accident it caused.

`experiments/edit-loop/pipeline_run.sh` execs `step_profile record -- … make … image`
directly (line 60). It accepts extra words after the output path only as make targets via
`IMAGE_TARGETS`, so `pipeline_run.sh TREE OUT config boot --dry-run-flag` runs `config`
and `boot` **for real**; make ignores the unknown extra word and prints nothing alarming.
That switched the persistent tree to 03-filesystems and started the native link, which a
command timeout killed mid-LTO.

The dry-run form for a build is the make one, which needs no tree state:

    make -n -f tools/aot/tree.mk T=<tree> RUNG=<rung> JOBS=<n> \
      OUT=<out> IMAGE_TARGETS="config boot" image

`tree config` writes only two files (`kernel.config`, `inputs/measurement.json`) and
`write_if_changed` keeps an unchanged rung's bytes and mtime, so restoring a mislabeled
tree is `python3 -m tools.aot.tree config --tree <tree> --rung <the rung the images are>`
(about 10 s), verified by md5 against the value the file held before.
