#pragma once
#include <linux/types.h>
#define rcu_assign_pointer(p,v) WRITE_ONCE(p,v)
#define rcu_dereference_raw(p) READ_ONCE(p)
