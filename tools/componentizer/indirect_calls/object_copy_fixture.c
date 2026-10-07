/* Two objects share a field, but the copy reads only the named source. */
struct source_methods { long (*run)(long); };
struct destination_methods { long (*invoke)(long); };
__attribute__((noinline)) long add(long x) { return x+7; }
__attribute__((noinline)) long xor_value(long x) { return x^85; }
struct source_methods source_add={add},source_xor={xor_value};
struct destination_methods destination={add};
static __attribute__((noinline)) void copy_method(const struct source_methods *src,
                                                 struct destination_methods *dst) {
    dst->invoke=src->run;
}
long caller(long x) {
    copy_method(&source_add,&destination);
    return destination.invoke(x);
}
long source_caller(const struct source_methods *src,long x) { return src->run(x); }
