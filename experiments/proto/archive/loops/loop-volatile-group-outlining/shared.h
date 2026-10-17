struct Data { unsigned long count, seed, selector, result, observed; };
#define PATHS 8
#define MIX(i) (0x9e3779b97f4a7c15UL * ((i) + 1UL))
#define TAG(i) (17UL * (i) + 3UL)
// Index, ascending mask, descending mask. Shared with the native oracle.
#define BOUND_CASES(X) \
  X(0, 1, 63) X(1, 3, 47) X(2, 7, 31) X(3, 15, 23) \
  X(4, 23, 15) X(5, 31, 7) X(6, 47, 3) X(7, 63, 1)
