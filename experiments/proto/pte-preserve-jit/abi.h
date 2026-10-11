// SPDX-License-Identifier: GPL-2.0-only
#pragma once
using PteWord = unsigned long long;
struct Counts {
 PteWord pid, start, end, calls, changed, not_present, writable;
};
