# WAKEUP_PREEMPTION plan review, 2026-11-30

Fresh reviewer wakeup_plan_review: scientifically reasonable supporting
experiment. One executable defect: realtime CLI hardcodes the two prior
configs; use the existing scheduler_scopes API or a generic config option.
Root supplied --scheduler-config and will record its actual dry/run command.

Reviewed facts: features.h defaults WAKEUP_PREEMPTION true; patch changes
only its one guard. Global-on remains image, global-off publishes off
component, scoped phase publishes off to PostgreSQL while nginx stays on.
Workloads and all six measurements match earlier scheduler definitions.
Selection follows the triggering task; runqueue state and phase order are
shared effects, so this does not isolate causal performance. Report contrary
and mixed effects too. No extra baseline, repeat or image change requested.
