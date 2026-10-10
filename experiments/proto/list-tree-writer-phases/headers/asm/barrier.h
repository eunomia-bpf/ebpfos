#pragma once
#define smp_store_release(p,v) WRITE_ONCE(*(p),v)
#define smp_load_acquire(p) READ_ONCE(*(p))
