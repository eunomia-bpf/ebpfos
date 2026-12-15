// SPDX-License-Identifier: GPL-2.0-only
#include "derived_resource_flow.h"
#include <cassert>
using namespace ebpfos::contexts;
int main() {
 using A=ResourceAction;
 auto balanced=checkedResourceFlow({{0,{{A::Acquire,"lock",{}},{A::Require,"lock",{}},{A::Release,"lock",{}}},{1}},{1,{},{}}},0);
 assert(balanced.complete && balanced.required.empty() && balanced.acquired.empty());
 assert(balanced.excluded==std::set<std::string>({"lock"}));
 auto borrowed=checkedResourceFlow({{0,{{A::Require,"ref",{}},{A::Require,"rcu",{}}},{}}},0);
 assert(borrowed.complete && borrowed.required==std::set<std::string>({"ref","rcu"}));
 assert(borrowed.excluded.empty());
 auto cycle=checkedResourceFlow({{0,{{A::Require,"ref",{}},{A::Release,"ref",{}},{A::Acquire,"ref",{}}},{}}},0);
 assert(cycle.complete && cycle.invalidated.count("ref") && cycle.released.empty());
 auto join=checkedResourceFlow({{0,{},{1,2}},{1,{{A::Acquire,"lock",{}}},{3}},{2,{},{3}},{3,{{A::Require,"lock",{}}},{}}},0);
 assert(!join.complete); // Cannot invent ownership at the unprotected branch.
 auto loop=checkedResourceFlow({{0,{},{1}},{1,{{A::Acquire,"lock",{}},{A::Release,"lock",{}}},{1,2}},{2,{},{}}},0);
 assert(loop.complete && loop.required.empty());
 auto ref=checkedResourceFlow({{0,{{A::Acquire,"child","parent"},{A::Release,"child",{}}},{}}},0);
 assert(ref.complete && ref.required.count("parent"));
 auto opaque=checkedResourceFlow({{0,{{A::Unknown,{},{}}},{}}},0);
 assert(!opaque.complete);
 auto releases=checkedResourceFlow({{0,{{A::Require,"ref",{}}},{1,2}},{1,{{A::Release,"ref",{}}},{3}},{2,{},{3}},{3,{},{}}},0);
 assert(!releases.complete); // A must-held intersection cannot hide this loss.
 auto missing=checkedResourceFlow({{0,{{A::Acquire,{},{}}},{}}},0);
 assert(!missing.complete);
 auto pointwise=checkedResourceFlow({{0,{{A::Release,"lock",{}},{A::Exclude,"lock",{}}},{}}},0);
 assert(pointwise.complete && pointwise.required.count("lock") && pointwise.released.count("lock") && pointwise.excluded.empty());
 auto conflicting=checkedResourceFlow({{0,{{A::Exclude,"lock",{}},{A::Release,"lock",{}}},{}}},0);
 assert(!conflicting.complete);
 auto heldExclusion=checkedResourceFlow({{0,{{A::Acquire,"lock",{}},{A::Exclude,"lock",{}},{A::Release,"lock",{}}},{}}},0);
 assert(!heldExclusion.complete);
 auto consumes=checkedResourceFlow({{0,{{A::Release,"borrow",{}}},{}}},0);
 assert(consumes.complete && consumes.required.count("borrow") && consumes.released.count("borrow"));
 assert(consumes.excluded.empty());
 auto irq=checkedResourceFlow({{0,{{A::RequireIrqsDisabled,{},{}}},{1}},
                       {1,{{A::RequireIrqsEnabled,{},{}}},{}},
                       {2,{{A::Unknown,{},{}}},{}}},0);
 assert(irq.complete && irq.requiresIrqsDisabled && irq.requiresIrqsEnabled && irq.touched.empty());
 auto unreachable=checkedResourceFlow({{0,{},{}},{1,{{A::RequireIrqsDisabled,{},{}}},{}}},0);
 assert(unreachable.complete && !unreachable.requiresIrqsDisabled && !unreachable.requiresIrqsEnabled);
}
