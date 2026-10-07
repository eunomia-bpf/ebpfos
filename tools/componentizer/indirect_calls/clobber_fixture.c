struct operations { long (*run)(long); };
long target(long x) { return x + 1; }
const struct operations table = {target};
long caller(const struct operations *ops,long x) { return ops->run(x); }
void erased_store(void **destination,void *value) { *destination = value; }
void erased_bits(unsigned long *destination,unsigned long value) { *destination = value; }
