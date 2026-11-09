# Plan review, 2026-11-09

A fresh read-only reviewer judged the catalog stage executable and identified
these limits before a real run:

- Retained compilation products use `component_link/link.cpp` with
  `--units --compiled-units --members`; `compose/link.cpp` has a different
  provider-only interface. Reuse the actual retained-unit route.
- Task-view discovery exposes ordinary native entries and can yield many
  singleton roots. Multi-member and multi-entry counts are reported alongside
  private members and external imports. Size alone does not establish a
  substantial behavior-changing implementation closure.
- Existing kernel workqueue/timer paths still need originating-composition
  capture; softirq execution enters a global mapping. The full experiment
  remains dependent on implementing and measuring consistent inheritance.
- Operations-table selection writes `file::f_op`, suggesting object-bound
  descriptor behavior; mapping-based selection can follow the recipient.
  The actual selected route and transferred-descriptor executions decide.
- Concrete applications and whole-closure variants follow image discovery.
  The full matrix stays pending until those actual inputs run.

The plan retains all requested failure conditions. Discovery is preparation,
and the later full composition result will require independent execution
observations. No claimed full-experiment success follows from this review.
