/* SPDX-License-Identifier: GPL-2.0-only */
/* Identical storage declarations for source analysis and the native guest. */
#ifndef LAYOUT_POPULATION_SOURCE_H
#define LAYOUT_POPULATION_SOURCE_H
struct geometry_leaf {unsigned long value;};
struct geometry_root {
 unsigned char lead;
 struct geometry_leaf cells[2][3];
 struct geometry_leaf *not_embedded;
};
static struct geometry_root geometry_roots[2]={
 {.lead=1,.cells={{{11},{12},{13}},{{21},{22},{23}}}},
 {.lead=2,.cells={{{31},{32},{33}},{{41},{42},{43}}}}
};
#endif
