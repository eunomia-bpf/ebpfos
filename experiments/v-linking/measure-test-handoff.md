# MEASURE full-test handoff to V

The make-test-final-current.log host run failed both archive/debug-prefix
cases in runtime/tests/test_layout_sources.py. `plan-epoch` reached
runtime/link/layout_flow.py:42 and raised `KeyError: id` while deriving calls
from source-user data. The current focused replay passes all cases in that
file and test_native_memory_contracts.py; raw replay is
results/measure-development/final-failures-recheck.log. MEASURE changed no
layout planner, source scanner or foreign test. A combined current-source
full check has completed, as recorded below.

The completed combined full check fails the private-holder control in
runtime/tests/test_private_layout_users.py:49. The current focused replay
reproduces it: publication reports users layout_sum, rt_users_add and
rt_users_read, while the control expects only layout_sum. The expected
entry targets still match. Raw full check: make-test-combined.log; current
replay: combined-failures-recheck.log, both under results/measure-development/.
This is a current planner/control disagreement, not just a stale rendered
source line. V owns the publication rule and its control. MEASURE changed
neither. M1 stays open while the full check fails; its command lands with
separate passing focused unit and KVM comparison controls.
