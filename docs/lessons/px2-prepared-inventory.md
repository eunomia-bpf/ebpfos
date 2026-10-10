# Function numbers belong to one prepared module

Reusing an older WK inventory with a newer prepared module selected different
functions: `schedule` moved from 4330 to 4334. Evidence: invalid
`results/proto-core-verifier-size-20261010/` versus the name-checked
`results/proto-core-verifier-size-20261010-matched/`; the prototype now uses the
matching inventory and checks the extracted root name before compilation.
Trade-off: numbers make bounded extraction cheap, but only names checked against
the actual extracted IR prevent plausible counts and failures being attributed
to the wrong source function. This check catches an observed measurement bug.
