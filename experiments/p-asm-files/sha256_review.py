#!/usr/bin/env python3
"""Bounded numerical test oracle; never a replacement compiled body.

Compression equations/constants: NIST FIPS 180-4, sections 4.1.2, 4.2.2, 6.2.2.
https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.180-4.pdf
"""
MASK = (1 << 32)-1
CONSTANTS = (
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2,
)


def rotate(value, count):
    return ((value >> count) | (value << (32-count))) & MASK


def compress(state, block):
    schedule = [int.from_bytes(block[i:i+4], 'big') for i in range(0, 64, 4)]
    for i in range(16, 64):
        x, y = schedule[i-15], schedule[i-2]
        small0 = rotate(x, 7) ^ rotate(x, 18) ^ (x >> 3)
        small1 = rotate(y, 17) ^ rotate(y, 19) ^ (y >> 10)
        schedule.append((schedule[i-16]+small0+schedule[i-7]+small1) & MASK)
    a, b, c, d, e, f, g, h = state
    for word, constant in zip(schedule, CONSTANTS):
        choice = (e & f) ^ ((~e) & g)
        majority = (a & b) ^ (a & c) ^ (b & c)
        big0 = rotate(a, 2) ^ rotate(a, 13) ^ rotate(a, 22)
        big1 = rotate(e, 6) ^ rotate(e, 11) ^ rotate(e, 25)
        first = (h+big1+choice+constant+word) & MASK
        second = (big0+majority) & MASK
        a, b, c, d, e, f, g, h = (first+second) & MASK, a, b, c, (d+first) & MASK, e, f, g
    return [(before+after) & MASK for before, after in zip(state, (a, b, c, d, e, f, g, h))]


def expected_case(seed):
    mask64 = (1 << 64)-1
    state = bytearray().join((((i*0x0102030405060708) ^ (seed*0x1717171717171717) ^ 0xa5a5a5a5a5a5a5a5) & mask64).to_bytes(8, 'little') for i in range(16))
    source = b''.join((((i*0x0807060504030201) ^ (seed*0x0101010101010101) ^ 0x5a5a5a5a5a5a5a5a) & mask64).to_bytes(8, 'little') for i in range(16))
    offset = 8+((seed >> 2) & 7)
    words = [int.from_bytes(state[offset+i:offset+i+4], 'little') for i in range(0, 32, 4)]
    for block in range(1+(seed & 1)):
        words = compress(words, source[block*64:(block+1)*64])
    state[offset:offset+32] = b''.join(word.to_bytes(4, 'little') for word in words)
    result = state+source
    return [int.from_bytes(result[i:i+8], 'little') for i in range(0, 256, 8)]
