struct operations { long (*run)(long); };
long target(long x) { return x + 1; }
const struct operations table = {target};
long caller(const struct operations *ops,long x) { return ops->run(x); }
unsigned long observe_address(const struct operations *ops) { return (unsigned long)ops->run; }
long other(long x) { return x-1; }
static long (*const callback_table[])(long) = {target,other,target};
long table_caller(unsigned index,long x) { return callback_table[index%3](x); }
unsigned long observe_table_address(unsigned index) {
    return (unsigned long)callback_table[index%3];
}
