// SPDX-License-Identifier: GPL-2.0-only
/* Standalone build of RT's common view publisher, including negative contexts. */
#ifdef PP_MANAGER_SECTION
#define RT_VIEW_SECTION PP_MANAGER_SECTION
#endif
#include "../rt-live/function_views.bpf.c"
