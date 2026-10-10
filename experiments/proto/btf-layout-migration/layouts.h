#ifndef PX1_LAYOUTS_H
#define PX1_LAYOUTS_H
struct old_layout {
 unsigned long long count;
 unsigned int id;
 int balance;
 unsigned int flags;
 unsigned long long removed;
};
struct new_layout {
 unsigned long long flags;
 long long balance;
 unsigned int id;
 unsigned int added;
 unsigned long long count;
};
#endif
