// SPDX-License-Identifier: GPL-2.0-only
// Retain this static function without changing its Linux source or headers.
#include "mm/percpu.c"
__attribute__((used)) typeof(&pcpu_find_zero_area) proto_zero_area_address = pcpu_find_zero_area;
