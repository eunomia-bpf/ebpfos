struct operations { long (*run)(long); };
long target(long x) { return x + 1; }
const struct operations table = {target};
long caller(const struct operations *ops,long x) { return ops->run(x); }
void erased_store(void **destination,void *value) { *destination = value; }
void erased_bits(unsigned long *destination,unsigned long value) { *destination = value; }
/* Private linkage alone does not prevent aliases once its address escapes. */
static unsigned long escaped_word;
void *erased_address(void) { return &escaped_word; }
void escaped_data_store(unsigned long value) { escaped_word=value; }
