# Recording results

Maintainer rules (2026-12-01), binding for every measurement, record, document, commit message and report in this repository:

- Record faithfully. A result is written as measured: the numbers, the run or job id, the commit, the command, and the conditions that the run itself recorded as measured values.
- Add no evaluation. Do not label any result or run as invalid, unusable, an artifact, starved, noisy, 假象, 不成立, or "did not reproduce", and do not mark data as void. A later run is new data under its own recorded conditions and is listed beside the earlier one.
- Do not infer execution conditions. Write a condition (host load, other loads, client saturation, placement, contention) only when a run recorded it as a measured value.
- Unfavourable numbers come first. Work starts from the results that are unfavourable to the paper, with the goal of improving their performance; any check applied to one result is applied to all results alike.
- Favourable results are not re-examined, re-explained or re-analysed until the maintainer allows it.
- A cohort runs once. Every run and number stays.
- Mark no data as invalid (maintainer, 2026-12-01: "禁止标记任何数据失效"; this holds in every Workspace).
- Commit before every performance run (maintainer, 2026-12-01: "提交性能测试之前必须 commit 一次"): the code, configuration and scripts a performance run uses are committed and pushed before the run is submitted, and the run's record names that commit.
