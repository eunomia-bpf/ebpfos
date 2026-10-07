struct operations { long (*run)(long); };
long target(long x) { return x + 1; }
const struct operations table = {target};
long caller(const struct operations *ops,long x) { return ops->run(x); }
unsigned long observe_address(const struct operations *ops) { return (unsigned long)ops->run; }
