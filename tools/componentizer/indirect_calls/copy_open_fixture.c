struct first { long (*run)(long); };
struct second { long (*invoke)(long); };
long target(long x) { return x+1; }
struct first a={target};
struct second b={target};
void forward(struct first *a,struct second *b) { b->invoke=a->run; }
void backward(struct first *a,struct second *b) { a->run=b->invoke; }
void unknown(struct second *b,long (*fn)(long)) { b->invoke=fn; }
long caller(struct first *a,long x) { return a->run(x); }
