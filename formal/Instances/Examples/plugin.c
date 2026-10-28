#include "plugin.h"
/* Original plugin work: direct private load, direct identical shared store.
 * No version lookup, permission guard or call accounting is inserted. */
uint64_t plugin_request(struct plugin_cells *cells)
{
 unsigned value = atomic_load_explicit(cells->tenant, memory_order_relaxed);
 atomic_store_explicit(cells->shared, 1, memory_order_relaxed);
 return ((uint64_t)PLUGIN_VERSION << 32) | value;
}
