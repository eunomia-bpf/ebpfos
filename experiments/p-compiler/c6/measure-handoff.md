# MEASURE handoff to INLINEASM

The saved diagnostic comparison in experiments/measure/counting/analysis.md
finds the BPF inline-assembly backend failure among the old checked bindings
that are native on the component path. This is an entire backend failure
class, with examples and overlapping causes retained by EXTRACT. It uses
older compiler inputs and establishes no gain or regression from current C6
work. P and COMPILE2 have the other compiler classes; WK has packaging, and
U/VERIFY2/VERIFY3 have the recorded verifier causes. MEASURE builds no repair.
