/* A record index selects an instance; the following member stays second. */
struct methods { long (*first)(long); long (*second)(long); };
long first_target(long x) { return x+1; }
long second_target(long x) { return x+2; }
struct methods tables[2]={{first_target,second_target},{first_target,second_target}};
long caller(struct methods *ops,unsigned index,long x) { return ops[index].second(x); }
