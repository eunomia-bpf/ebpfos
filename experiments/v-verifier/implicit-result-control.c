/* Generic integer result storage and byte-address observations. */
typedef unsigned long word;
struct result { word sum, bytes, extra; };
static inline struct result make_result(word sum, word bytes, word extra)
{
    struct result r = {sum, bytes, extra};
    return r;
}
static __attribute__((noinline)) struct result implicit_result(const void *source, word count)
{
    /* This control's API accepts at most four reads; larger counts fail. */
    if (count > 4)
        return make_result(0, (word)-1, count);
    const word *start = source, *cursor = start;
    word sum = 0, extra = 0;
    for (word iteration = 0; iteration < count; ++iteration) {
        word value = *cursor;
        word step = 1 + (value & 1);
        sum ^= value * 0x9e3779b97f4a7c15UL;
        extra += step;
        cursor += step;
    }
    return make_result(sum, (word)cursor - (word)start, extra);
}
__attribute__((noinline)) word implicit_result_control(word first, word second)
{
    word data[8] = {first, second, first ^ second, first + second,
                   first * 3, second * 5, first - second, ~first};
    struct result r = implicit_result(data, second & 7);
    return r.sum ^ (r.bytes * 13) ^ (r.extra * 31);
}
struct request { word argument[5], result; };
__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct request *request)
{
    request->result = implicit_result_control(request->argument[0], request->argument[1]);
    return 0;
}
