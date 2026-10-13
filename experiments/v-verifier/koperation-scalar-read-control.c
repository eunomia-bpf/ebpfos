/* A decoded scalar KOperation read retains its independently checked extent. */
typedef unsigned long word;
#ifdef KOP_CALLBACK_READERS
// The existing reader family also covers source-bounded private state with
// optional read addresses and a separately checked scalar output.
__attribute__((noinline)) word koperation_reader_fold(word *out,
    const word *left, const word *right, word count, word seed)
{
    if (!out) return 7;
    word value = seed;
    unsigned i = 0;
    for (; i < 4097 && i < count; ++i) {
        if (left && (seed & 1)) value += left[i & 1] ^ i;
        if (right && (seed & 2)) value ^= right[i & 1] + i;
    }
    *out = value;
    return value ^ i;
}
#endif
#ifdef KOP_REQUIRED_BYTE_READER
typedef unsigned char input_element;
#elif defined(KOP_OPTIONAL_BYTE_READER)
typedef const unsigned char input_element;
#else
typedef const word input_element;
#endif
__attribute__((noinline)) word koperation_scalar_read(input_element *pointer)
{
    word value;
#ifndef KOP_REQUIRED_BYTE_READER
    if (!pointer)
        return 0;
#endif
    __asm__ volatile("1: movq %1,%0\n2:\n"
        ".pushsection __ex_table, \"aM\", @progbits, 12\n"
        ".balign 4\n.long 1b-.\n.long 2b-.\n.long 20\n.popsection"
        : "=r"(value) : "m"(*(const word *)pointer));
    return value;
}
__attribute__((noinline)) word koperation_read_control(word first, word second)
{
#ifdef KOP_CALLBACK_READERS
    word left[2] = {first * 0x9e3779b97f4a7c15UL, second};
    word right[2] = {second ^ 0xa5a55a5aUL, first};
    word output = first;
    word result = koperation_reader_fold(&output, left, right, second & 8191, first);
    return result ^ (output * 37);
#elif defined(KOP_READER_NULL_INPUT)
    return koperation_scalar_read(0) ^ first ^ second;
#elif defined(KOP_READER_SHORT_INPUT)
    static unsigned char short_input[7];
    short_input[0] = (unsigned char)first;
    return koperation_scalar_read((input_element *)short_input) ^ first ^ second;
#else
    word words[2] = {first * 0x9e3779b97f4a7c15UL, second};
#ifdef KOP_OPTIONAL_BYTE_READER
    return koperation_scalar_read(second & 3 ? (input_element *)(words + (second & 1)) : 0) ^ first;
#else
    return koperation_scalar_read((input_element *)(words + (second & 1))) ^ first;
#endif
#endif
}
#if defined(KOP_READER_NULL_INPUT) || defined(KOP_READER_SHORT_INPUT)
char instruction_reader_control_license[] __attribute__((section("license"))) = "GPL";
#endif
struct request { word argument[5], result; };
__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct request *request)
{
    request->result = koperation_read_control(request->argument[0], request->argument[1]);
    return 0;
}
