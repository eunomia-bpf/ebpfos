# The differential runner expects compressed derived units

`run-scalar-differential.py --bpf-unit` always gzip-decompresses its input;
the filename does not select a format. Passing derived raw bitcode failed
with `BadGzipFile: Not a gzipped file (b'BC')` before either KVM guest ran.
Compressing that same derived unit fixed the invocation. Canonical IR stayed
at its existing path.

Evidence: [raw archive](../../results/v-finite-loads-20261010.tar.gz),
`unit-format-error.log`, `differential-unit-format-error/commands.json`, and
the successful `differential-fixed/commands.json`. This is an orchestration
format fact; the rejected invocation provides no execution evidence.
