struct operations { long (*run)(long); };
long target(long x) { return x + 1; }
struct operations table = {target};
long caller(const struct operations *ops,long x) { return ops->run(x); }
extern void external_writer(struct operations *ops);
void update(void) { external_writer(&table); }
