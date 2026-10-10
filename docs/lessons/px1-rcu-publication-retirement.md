# Publishing a binding is not retiring the old version

Four-vCPU native KVM measurements put entry publication at 30–250 ns and
RCU retirement at 35.89–207.75 ms (32 replacements under four-thread load).
Zero mixed markers and zero calls after retirement were observed in
60,650,745 calls. Raw: `results/px1-rcu-20261010c/console.log.gz`.

The ordinary-call control contains RCU read-side operations and an indirect
binding; it cannot substantiate the zero-per-call-cost direct binding in
`docs/design.md` (Safety and Performance). Host timing noise also overwhelms
a precise overhead estimate. The experiment distinguishes publication from
retirement, and bounded observations from a protocol proof.
