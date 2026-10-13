/* A decoded scalar KOperation read retains its independently checked extent. */
typedef unsigned long word;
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
#ifdef KOP_READER_NULL_INPUT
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
