/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_ENUM_EPOCH_TYPES_H
#define RT_ENUM_EPOCH_TYPES_H
enum v_old_status {V_OLD_IDLE=-1,V_OLD_READY=7,V_OLD_BUSY=23,V_OLD_BUSY_ALIAS=23};
enum v_new_status {V_NEW_IDLE=-9LL,V_NEW_READY=1LL<<40,V_NEW_BUSY=1LL<<41,V_NEW_BUSY_ALIAS=1LL<<41};
struct v_enum_old {enum v_old_status status;unsigned int count;unsigned long long spare;};
struct v_enum_new {unsigned long long count;enum v_new_status status;};
#endif
