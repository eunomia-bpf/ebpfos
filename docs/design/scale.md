# Scale

| Dimension | Value | Source |
|---|---|---|
| Compiled to eBPF | 16,540 | census 2026-10-24 |
| Running in place as verified eBPF | 1,465 (3,707 on 10-19; regression under repair) | census, regression matrix |
| Relinkable with a native version | pending (F1) | V |
| Bindable per process or per object | pending (F2) | RT |
| Real fixes reaching the verifier | 57/100 | change study |
| Changed pairs decided by the differential contract | 20/103 checkable, 6 allowed | change study |

## Current numbers (as of 2026-10-25; see experiments/wk-whole-kernel/STATUS.md for the latest)

| Dimension | Value | Source |
|---|---|---|
| Compiled to eBPF | 16,540 | census 2026-10-24 |
| Running in place as verified eBPF | 1,465 (3,707 on 10-19; regression under repair) | census, regression matrix |
| Relinkable with a native version | pending (F1) | V |
| Bindable per process or per object | pending (F2) | RT |
| Real fixes reaching the verifier | 57/100 | change study |
| Changed pairs decided by the differential contract | 20/103 checkable, 6 allowed | change study |
