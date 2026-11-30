# TCP plan review, 2026-11-30

Fresh reviewer: tcp_plan_review. One review discussion; diagnostics inform
execution and do not select or remove results.

Initial response: native QEMU batching at5/10/20ms is a sound preflight,
distinct from netem delay/rate/loss. The execution uncertainty is actual
socket selection: --objects rejects task contexts and object binding uses
cgroup at the cold path. Connections precede publication. Confirm socket
epoch rebinding and candidate callback execution; do not substitute loader
receipts or cgroup membership for that observation. Frozen ownership-path
inspection continues while the independent RTT calibration runs.

Root action: calibration has no component publication and remains executable.
The component cohort needs executed socket-selection observations. Its
prepared entries remain preparation numbers, with no claimed execution.

Final initial review: frozen PLT task resume uses object0, rejected by
--objects. Package2973 has6 text entries and0 operations-table bytes.
The pinned source's only ebpfos_task_rule_request caller is io_uring.
Ordinary nginx/Redis socket traffic therefore has no demonstrated path to
these text versions. Resolve via existing whole-component/operations
machinery and actual socket-attributed callback observations before
interpreting service rates. A targeted follow-up inspects that existing
packaging path; RTT calibration remains independent. No extra baselines,
repetitions or image changes were requested.
