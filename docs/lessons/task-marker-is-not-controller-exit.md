# A task marker is not a controller exit record

The compilation/services runner waited for build.done, written by Python
after build-metrics.json. Its build subshell inherited set-e. A Python error
before the metrics write therefore exited the subshell without build.done,
while the separate hold script continued waiting for that file.

The outer shell now records build-controller.rc after the command, preserving
the command's actual exit status. Hold waits for that lifecycle record and
still requires both the controller and the original task marker to succeed.
The task command, its internal clock, clients and timeout values are unchanged.
Metrics remain necessary; a successful shell exit does not create task data.

The observed1516 original arm timed out after600 seconds of console silence.
Its output does not reveal whether this particular failure path occurred.
Do not attribute that timeout to an early Python exception without its output.
The four revised stat/clockevent arm scripts pass shell syntax preparation;
that preparation is not a runtime failure-path test. Evidence is retained in
[the agent-loop report](../../experiments/usecases/uc2-agent-self-change/will-agent-20261124/analysis.md)
and its controller-previews.json and measurement-1516/control records.
