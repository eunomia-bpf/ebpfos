// SPDX-License-Identifier: GPL-2.0-only
// Host fixture for assembly storage whose C declaration supplies a real type.
typedef struct { unsigned long entry; } pageword;
extern pageword assembly_pagewords[2];
extern pageword assembly_short_words[2];
extern pageword assembly_unsized_words[];
extern pageword assembly_fraction_words[];
extern pageword assembly_zero_words[];
extern void *assembly_pointer_array[2];

__attribute__((noinline,used,section("fentry/fixture")))
unsigned long read_word(const pageword *word) { return word->entry; }
__attribute__((noinline,used)) pageword *zero_words(void) { return assembly_zero_words; }

int main(void)
{
    return read_word(&assembly_pagewords[0]) != 7 ||
           read_word(&assembly_pagewords[1]) != 11 ||
           read_word(&assembly_short_words[0]) != 3 || assembly_pointer_array[0] != 0 ||
           read_word(&assembly_unsized_words[2]) != 19 ||
           read_word(&assembly_fraction_words[0]) != 23;
}
