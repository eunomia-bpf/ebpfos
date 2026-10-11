/* A decoded scalar KOperation read retains its independently checked extent. */
typedef unsigned long word;
__attribute__((noinline)) word koperation_scalar_read(const word *pointer)
{
    word value;
    if (!pointer)
        return 0;
    __asm__ volatile("1: movq %1,%0\n2:\n"
        ".pushsection __ex_table, \"aM\", @progbits, 12\n"
        ".balign 4\n.long 1b-.\n.long 2b-.\n.long 20\n.popsection"
        : "=r"(value) : "m"(*(const word *)pointer));
    return value;
}
__attribute__((noinline)) word koperation_read_control(word first, word second)
{
    word words[2] = {first * 0x9e3779b97f4a7c15UL, second};
    return koperation_scalar_read(words + (second & 1)) ^ first;
}
struct request { word argument[5], result; };
__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct request *request)
{
    request->result = koperation_read_control(request->argument[0], request->argument[1]);
    return 0;
}
