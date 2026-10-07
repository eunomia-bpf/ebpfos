struct operations { long (*run)(long); };
long add(long x) { return x+7; }
long xor_value(long x) { return x^85; }
struct operations table={add};
static inline long (*forward(long (*fn)(long)))(long) { return fn; }
static __attribute__((noinline)) void constructor(struct operations *ops,long (*fn)(long)) {
    ops->run=forward(fn);
}
void producer(unsigned which) { constructor(&table,which ? xor_value : add); }
long caller(struct operations *ops,long x) { return ops->run(x); }
