struct operations { long (*run)(long); };
long target(long x) { return x + 1; }
struct operations table = {target};
long caller(const struct operations *ops,long x) { return ops->run(x); }
void untraced_call(void (*effect)(void)) { effect(); }
