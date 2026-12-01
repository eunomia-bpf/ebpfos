C1 is complete: the production compiler uses an existing per-CPU KOperation,
then typed `bpf_this_cpu_ptr`, with whole-function native retention for an
unlowerable body. The existing [whole-class comparison](../../u-verifier/percpu-20261028/analysis.md)
records 1,790 compiled functions out of 1,901 and 111 whole native functions.
This step additionally removes the offset matcher's initializer requirement:
an external `this_cpu_off` declaration now selects the same matching native
template. The previous compiler refuses that form; the current compiler
lowers it. Actual KVM execution passes 512 comparisons across four CPUs for
defined and external offsets and both lowering routes. Both generated machine
bodies use GS and contain no calls. The full `make test` run passes 1,553 host
tests and 345 compiler tests; five host tests skip prepared inputs and 201
compiler cases are unsupported. Raw output is in `results/p-c1/`; commands and
inputs are described by [config.json](config.json), and the workstream appends results
to [results.csv](../results.csv). These focused entry programs establish no new
Linux-function total or whole-image count of static member verification; WK
owns the next milestone census.
