#pragma once
#include <stddef.h>
#include <stdbool.h>
struct list_head { struct list_head *next,*prev; };
struct hlist_node { struct hlist_node *next,**pprev; };
struct hlist_head { struct hlist_node *first; };
#define __always_inline inline __attribute__((always_inline))
#define __must_check
#define READ_ONCE(x) (*(volatile __typeof__(x) *)&(x))
#define WRITE_ONCE(x,v) do { (*(volatile __typeof__(x) *)&(x))=(v); } while(0)
#define likely(x) (x)
#define unlikely(x) (x)
#define CONFIG_ILLEGAL_POINTER_VALUE 0xdead000000000000
