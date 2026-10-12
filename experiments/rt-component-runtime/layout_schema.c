/* SPDX-License-Identifier: GPL-2.0-only */
#include "layout_types.h"
#include "layout_fixture.h"
struct rt_layout_old_storage old_schema;
struct rt_layout_new_storage new_schema;
struct rt_layout_control_data handover_schema;

#ifdef RT_LAYOUT_HANDOVER
#include "handover_fixture.h"
struct rt_handover_request runtime_request_schema;
struct rt_handover_data runtime_gate_schema;
#endif
