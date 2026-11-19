# Retired whole-image entry fragments

`run_entry.py` preserves the original `main` parser/watch function from
`tools/eval/whole_image/run.py` at `ec9013eb6d`, plus its argparse import.
The function body is unchanged. This is a historical fragment whose globals
belong to that original module, not a relocated runnable command.

The evaluation registry no longer exposes `run`, and no tracked Python caller
invokes this entry. The live module retains every compiler-stage API and
module value. Historical report text and configs remain unchanged. No source
snapshot, build or guest was run during the move. The live pointer is
[tools/eval/whole_image/README.md](../../../../tools/eval/whole_image/README.md).
