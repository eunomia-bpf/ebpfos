/* SPDX-License-Identifier: GPL-2.0-only */
#include "layout_types.h"
#if defined(RT_LAYOUT_ESCAPE)
void rt_relayout_refusal(struct minmax *object,struct minmax **saved) { *saved=object; }
#elif defined(RT_LAYOUT_DYNAMIC)
unsigned int rt_relayout_refusal(struct minmax *object,unsigned int index)
{ if(index>=3)return 0;return object->s[index].v; }
#elif defined(RT_LAYOUT_UNCLOSED)
extern unsigned int rt_unknown_layout_user(struct minmax *);
unsigned int rt_relayout_refusal(struct minmax *object) { return rt_unknown_layout_user(object); }
#else
#error select refusal
#endif
