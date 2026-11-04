/* SPDX-License-Identifier: GPL-2.0-only */
#pragma once
#include "api.h"
struct wk_crc_price_request {u32 count,length;unsigned long long sum,elapsed;};
static_assert(sizeof(wk_crc_price_request)==24 && sizeof(wk_crc_owner)==8208,"CRC fixture layout");
