# Reports

The maintainer writes these reports from `git log`, the hourly checks and each workstream's last report.

- `daily/YYYY-MM-DD.md`: one report per UTC day, written shortly after the day ends. Each lists:
  - the headline numbers;
  - what each workstream landed;
  - incidents;
  - decisions, with the commits that record them;
  - open problems.
- `weekly/YYYY-Www.md`: one report per ISO week (Monday to Sunday, UTC), written after the week ends. Each covers:
  - how the headline numbers changed;
  - main results;
  - incidents;
  - decisions;
  - open problems;
  - the plan for the next week.

Reports are summaries. They do not replace `user-instruction.md` (operator statements), `design.md` (the design) or the experiment analyses.
