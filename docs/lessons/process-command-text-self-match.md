# A process matcher selected its own shell command

During the scoped 2026-10-10 U copy control, a stop command searched `ps` argument
text for both a QEMU command and the test's initrd path. The invoking shell
contained those literal matcher strings, selected itself and exited with signal
15 (tool exit 143). Evidence is retained in
`results/u-copy-regression-20261010.tar.gz`, `process-stop-diagnostic.json`;
the associated retry was not treated as a verifier verdict.

The correction selected the actual executable through `ps`'s `comm` field
before matching the task's initrd path. Command text alone includes scripts and
their search expressions. This is a diagnostic process-selection fact, not a
new kernel or compiler rule; shared-checkout work must preserve other lanes'
processes and outputs.
