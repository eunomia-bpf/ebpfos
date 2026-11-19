The current baseline command is `python3 -m tools.eval baseline summary`.
`calls.py`, `tty.py` and `sched_ext.py` retain their report functions for
reading saved samples. Their calculations and output formats are unchanged.

The retired build, replay and guest-launch handlers are preserved under
[archive/tools/eval/baselines](../../../archive/tools/eval/baselines/README.md).
They are absent from the current command registry. Historical experiment
configs, raw data and C/C++ fixtures remain at their original paths.
