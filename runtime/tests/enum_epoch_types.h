/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifndef RT_ENUM_EPOCH_TYPES_H
#define RT_ENUM_EPOCH_TYPES_H
#ifdef RT_ENUM_MEANING
/* The physical type is identical in both versions. Only declared meanings
 * change: old idle/ready/busy encode -1/7/23, new encode 23/-1/7. */
enum v_meaning_status {V_STATUS_IDLE=-1,V_STATUS_READY=7,V_STATUS_BUSY=23};
struct v_enum_state {enum v_meaning_status status;unsigned int count;unsigned long long spare;};
#define v_old_status v_meaning_status
#define v_new_status v_meaning_status
#define v_enum_old v_enum_state
#define v_enum_new v_enum_state
#define V_OLD_IDLE V_STATUS_IDLE
#define V_OLD_READY V_STATUS_READY
#define V_OLD_BUSY V_STATUS_BUSY
#define V_NEW_IDLE V_STATUS_BUSY
#define V_NEW_READY V_STATUS_IDLE
#define V_NEW_BUSY V_STATUS_READY
#else
enum v_old_status {V_OLD_IDLE=-1,V_OLD_READY=7,V_OLD_BUSY=23,V_OLD_BUSY_ALIAS=23};
enum v_new_status {V_NEW_IDLE=-9LL,V_NEW_READY=1LL<<40,V_NEW_BUSY=1LL<<41,V_NEW_BUSY_ALIAS=1LL<<41};
struct v_enum_old {enum v_old_status status;unsigned int count;unsigned long long spare;};
struct v_enum_new {unsigned long long count;enum v_new_status status;};
#endif /* RT_ENUM_MEANING */
#endif
