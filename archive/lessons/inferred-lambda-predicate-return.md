# A predicate lambda returned both bool and a container count

The [SC private-helper query](../history/data/sc-lifted-source-20261010.md) first failed during host compilation. The saved `source-after/static_calls/indirect_calls.h` returned bool on one branch and `loads.count(load)` (`size_type`, unsigned long) on another, without an explicit lambda return type. Clang rejected inconsistent return deduction; assignment to `std::function<bool(Value*)>` did not supply the lambda's return type. The [build observations](../history/data/sc-lifted-source-20261010.build-and-control-observations.csv) retain this diagnostic separately from corrected host controls.

A predicate can compare the count with zero, or declare its bool return type explicitly. The saved corrected source uses `loads.count(load) != 0`. Check the lambda's own return expressions before following secondary `std::function` conversion errors. This was a compiler-host build failure, with no verifier or guest outcome.
