// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Address identity needs neither a pointee layout nor dereference permission.
typedef unsigned long word;
typedef word (*callback)(word);
struct opaque;
static word cells[2];
struct range_source { unsigned char *begin; };
struct range_report { unsigned type; unsigned char *begin, *end, *next; };

__attribute__((noinline)) word v_address_bounds(const unsigned char *candidate,
        const struct range_source *source, struct range_report *report)
{
    unsigned char *begin=source->begin, *end=begin+16384;
    if(candidate<begin || candidate>=end)return 0;
    report->type=1;report->begin=begin;report->end=end;report->next=0;
    return 1;
}

__attribute__((noinline)) static word first_callback(word n) { return n + 17; }
__attribute__((noinline)) static word second_callback(word n) { return n ^ 31; }
__attribute__((noinline)) word v_equal_opaque(const struct opaque *p, const struct opaque *q)
{
    return p == q;
}
__attribute__((noinline)) word v_equal_callback(callback p, callback q)
{
    return p == q;
}
__attribute__((noinline,optnone,section("syscall"))) int __v_scalar_driver(word *input)
{
    if(input[0]&64) {
        static const word offsets[8]={~0UL,0,1,16383,16384,16385,32768,~1UL};
        word offset=offsets[input[0]&7];
        struct range_source source={.begin=(unsigned char *)input[1]};
        struct range_report report={.type=(unsigned)input[2],
            .begin=(unsigned char *)input[2],.end=(unsigned char *)input[3],
            .next=(unsigned char *)input[4]};
        word result=v_address_bounds((unsigned char *)(input[1]+offset),&source,&report);
        input[0]=result;input[1]=report.type;input[2]=(word)report.begin;
        input[3]=(word)report.end;input[4]=(word)report.next;input[5]=offset;
        return 0;
    }
    const struct opaque *p = (const struct opaque *)&cells[0];
    const struct opaque *q = (const struct opaque *)&cells[1];
    callback left = first_callback, right = second_callback;
    if (!(input[0] & 1)) p = (void *)0;
    if (!(input[1] & 1)) q = (void *)0;
    else if (input[0] & 2) q = (const struct opaque *)&cells[0];
    if (input[0] & 4) left = (void *)0;
    if (input[1] & 2) right = (void *)0;
    else if (input[0] & 8) right = first_callback;
    // Execute both real bodies so their address constants name emitted code.
    input[2] = first_callback(input[2]);
    input[3] = second_callback(input[3]);
    input[4] = v_equal_opaque(p, q);
    input[5] = v_equal_callback(left, right);
    return 0;
}
