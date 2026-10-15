# Retire the pushed packet-image bootstrap

Removed five inactive WK build paths, **4,591,616 allocated bytes**, after their analysis/CSVs matched pushed `dc112e459`. [Exact paths](bootstrap-retirement.csv). This removes the completed packet-bootstrap directory and four published reader/controller copies; compressed sources, serial output, init script, metadata and all compact extracts remain.

No live process argument or file descriptor points into these paths. The scheduler and BusyBox controllers, both serial waiters, whole-image controller, borrowed image and source/metadata readers remain intact. This retention step starts no compiler or guest and changes no admission, execution count, timing, verifier rule or budget. Raw check, init/serial copies and executed collector: `results/wk-sched-compiler-refresh-20261015T225224Z/packet-class-handoff/bootstrap-retirement/`.
