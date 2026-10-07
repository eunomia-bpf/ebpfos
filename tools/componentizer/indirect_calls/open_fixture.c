struct mutable_operation { long (*run)(long); };
long target_add(long x) { return x + 7; }
struct mutable_operation dynamic = {target_add};
void unknown_store(struct mutable_operation *ops,long (*value)(long)) { ops->run = value; }
long open_caller(struct mutable_operation *ops,long x) { return ops->run(x); }
static long (*callback_table[])(long) = {target_add,target_add,target_add};
void update_table(unsigned index,long (*value)(long)) { callback_table[index%3]=value; }
long table_caller(unsigned index,long x) { return callback_table[index%3](x); }
/* Taking the storage address leaves its writer set open. */
static long (*mutable_callback)(long)=target_add;
long (**escape_storage(void))(long) { return &mutable_callback; }
long escaped_storage_caller(long x) { return mutable_callback(x); }
/* A stored load needs its own dependency proof, even without address escape. */
static long (*copied_callback)(long)=target_add;
void copy_callback(unsigned index) { copied_callback=callback_table[index%3]; }
long copied_storage_caller(long x) { return copied_callback(x); }
