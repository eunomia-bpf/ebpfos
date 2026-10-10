# px1-release-work-descendant-20261010a

Raw: `results/px1-release-work-descendant-20261010a`. Date, storage and availability: [inventory](INDEX.md).

This native KVM module/client run measures a file-release callback queuing parent work that subsequently queues child work. Cases vary pending/running child state, parent/child joins and short/long hard-timer holds. The saved guest identifies Linux `7.1.8-00269-gb809cfaaf37b-dirty #63`, GCC 13.3.0 / GNU ld 2.42. Commands and build/console summaries define the inputs.

The CSV preserves held, intermediate and final references, parent/child callback storage, pending/active state, join returns and operation times. The client reports pass; parent and child reference acquisitions/returns balance and the final result has no live objects. Joining parent work leaves its queued descendant owning a reference and a stored callback; a separate child join/cancellation is needed before the fixture is freed. The kernel, observation storage and all callback code remain resident.

This is native asynchronous-lifetime evidence, with no BPF compilation/admission, unloaded-code trial, component replacement or universal cancellation proof. The measured times include deliberate holds and fixture draining. Current compiled runtime obligations remain separate.

CSV extracts: [px1-release-work-descendant-20261010a.001.csv](px1-release-work-descendant-20261010a.001.csv), [px1-release-work-descendant-20261010a.002.csv](px1-release-work-descendant-20261010a.002.csv).

Reader inspection version: 9.
Table format revision: 2.
