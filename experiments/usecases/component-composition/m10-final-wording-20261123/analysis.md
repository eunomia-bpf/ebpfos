# Final-image M10 and todo item8

Question: does the existing final-image run already cover the item's under-load publication/rollback observations?

Job1812 on c6426300d8, AOT6685696B/mtime1795245295036380412ns, has16 phases: four components, two scopes and two rounds. Its retained scoped CSV, raw observations.json, witness.json and per-phase receipts are the sources. This is a short host read of that completed run, with zero guest/build commands. [results.csv](results.csv) maps each part of the wording to its existing column.

All16 phases retain the same continuing processes, observe a published body, record exactly one body for the phase's spanning operation, match that body to the phase, bracket publication, and complete their deferred probe. Publication/restoration each equal1, other-task executions equal0, and shared data reads cross the two scopes. Each phase stamps3 operation intervals; its reported in-flight operation is the timer. Both applications advance under load. Thus item8's finite measured observations are already covered by the final-image run.

The hardware witness samples the recorded body, not every instruction of every operation. These16 observations support the measured consistency/confinement/deferred-work claims on this workload; they are not a general proof. Receipts report actual trusted execution and safety-proof-skipped logs. Registered/static coverage counts and normal-verifier proof are separate. No new benchmark, gate, kernel check or rerun is needed for this item.
