# Interrupted scheduler refresh

Raw `results/wk-sched-compiler-refresh-20261017T014628Z/` retains a compile-cache input FileNotFoundError after partial compilation. No completed verifier census or link gain. See [exact counts and recovery](../wk-durable-inputs-20261017/analysis.md) and [CSV](interruption.csv). The last completed827-function census remains234507.

The compressed table has4421 total rows,including outside-boundary states;only200 are canonical scheduler originals,198 compiled/2 not compiled,198 own bodies still not checked. [All200 actual partial originals](partial-functions.csv). No pending body is counted as admitted or refused.
