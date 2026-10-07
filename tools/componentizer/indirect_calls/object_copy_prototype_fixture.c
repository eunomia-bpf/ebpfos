/* Copying a value cannot repair an incompatible source-field assignment. */
struct alpha { long x; };
struct beta { long x; };
struct source_methods { long (*run)(struct alpha *); };
struct destination_methods { long (*invoke)(struct beta *); };
long beta_method(struct beta *b) { return b->x; }
struct source_methods source={(long (*)(struct alpha *))beta_method};
struct destination_methods destination={beta_method};
long caller(struct beta *b) {
    destination.invoke=(long (*)(struct beta *))source.run;
    return destination.invoke(b);
}
