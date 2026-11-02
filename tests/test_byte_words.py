"""F1 byte-word effects using the original native/BPF leaf source."""
from pathlib import Path
import subprocess


def test_byte_word_effects_and_counterexamples(tmp_path):
    root = Path(__file__).resolve().parents[1]
    examples = root / 'formal/Instances/Examples'
    source = tmp_path / 'byte_words.c'
    source.write_text(r'''#include "field_readers.h"
#include <assert.h>
#include <stdint.h>
#include <string.h>
int main(void)
{
    _Static_assert(sizeof(struct field_record) == 8, "record extent");
    const field_u32 values[] = {0, 1, 255, 256, 0x12345678U, 0x80000000U, 0xffffffffU};
    for (unsigned n = 0; n < sizeof(values) / sizeof(values[0]); ++n) {
        struct field_record guarded[3] = {{0xa5, 0xa5}, {0, 0}, {0x5a, 0x5a}};
        struct field_record *p = guarded + 1;
        field_set_key32(p, values[n]);
        field_set_private32(p, values[n] ^ 0xa5a5a5a5U);
        assert(field_key32(p) == values[n] && field_key64(p) == values[n]);
        unsigned char bytes[8]; memcpy(bytes, p, sizeof(bytes));
        for (unsigned b = 0; b < 4; ++b)
            assert(bytes[b] == (unsigned char)(values[n] >> (8 * b)));
        struct field_record decoded; memcpy(&decoded, bytes, sizeof(decoded));
        assert(field_key32(&decoded) == values[n]);
        assert(!memcmp(&decoded, p, sizeof(decoded)));
        struct field_record other = *p;
        field_set_private32(&other, ~field_private32(p));
        assert(field_key32(&other) == field_key32(p));
        struct field_record a = *p, b = *p;
        field_set_key32(&a, 11); field_set_private32(&a, 22);
        field_set_private32(&b, 22); field_set_key32(&b, 11);
        assert(!memcmp(&a, &b, sizeof(a)));
        field_set_key32(&a, 1); field_set_key32(&a, 2);
        field_set_key32(&b, 2); field_set_key32(&b, 1);
        assert(field_key32(&a) == 2 && field_key32(&b) == 1);
        assert(guarded[0].key == 0xa5 && guarded[0].private_word == 0xa5);
        assert(guarded[2].key == 0x5a && guarded[2].private_word == 0x5a);
    }
    unsigned char overlap[8] = {0}; uint32_t one = 1, observed;
    memcpy(overlap + 1, &one, sizeof(one));
    memcpy(&observed, overlap, sizeof(observed));
    assert(observed == 256); /* Different starts still overlap. */
    struct field_record narrow = {0, 0};
    field_set_key32(&narrow, (field_u32)(UINT64_C(1) << 32));
    assert(field_key64(&narrow) == 0); /* A 32-bit argument truncates 2^32. */
    return 0;
}
''')
    program = tmp_path / 'byte-words'
    subprocess.run(['clang-18', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror',
                    '-I', str(examples), str(source), str(examples / 'field_readers.c'),
                    '-o', str(program)], check=True)
    subprocess.run([program], check=True)
