# Native release-probe control, job 2501

Question: does removing fetch arguments permit release probes on the frozen image?

Setup: frozen c6426300d8 Native, existing nginx/Redis real-application control for 30 seconds, no replacement package, no image or component compilation. The full guest archive and serial are retained here.

| Observation | Result |
|---|---:|
| Functional control | pass |
| Redis checked / mismatches / client errors | 4000 / 0 / 0 |
| HTTP continuity failures | 0 |
| Location-only probe errors | 5 / 5 |
| Register-fetch probe errors | 5 / 5 |
| Release events | 0 |
| Frozen CC / LD / AR | 0 / 0 / 0 |

All attempts returned EINVAL; tracefs error_log was empty after each attempt. The former observer catches definition writes and enable writes together, so this result cannot locate the failing stage. It rules out claiming that changing $arg1 to %di solved the problem. No callback graph was loaded in this control, and no reclamation conclusion is made.

Conclusion: retain registration and enable outcomes separately, with tracefs state and kernel messages, in the next short application control. No full replacement cohort is repeated for this diagnostic.
