/* A destination of unknown identity can also write the named source. */
struct source_methods { long (*run)(long); };
struct destination_methods { long (*invoke)(long); };
long add(long x) { return x+7; }
struct source_methods source_add={add};
struct destination_methods destination={add};
void store_unknown(struct source_methods *dst,long (*fn)(long)) { dst->run=fn; }
long caller(long x) {
    destination.invoke=source_add.run;
    return destination.invoke(x);
}
