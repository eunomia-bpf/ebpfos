#ifndef FORMAL_PLUGIN_H
#define FORMAL_PLUGIN_H
#include <stdatomic.h>
#include <stdint.h>
struct plugin_cells { _Atomic unsigned *shared; _Atomic unsigned *tenant; };
typedef uint64_t (*plugin_call)(struct plugin_cells *);
#endif
