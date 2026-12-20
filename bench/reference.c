#include <stdint.h>

#define LEAF __attribute__((noinline, aligned(64)))

LEAF unsigned clang_copy(uint64_t x, uint64_t y, uint64_t z, uint64_t *out) {
    (void)y;
    (void)z;
    *out = x;
    return 0;
}

LEAF unsigned clang_inc(uint64_t x, uint64_t y, uint64_t z, uint64_t *out) {
    (void)y;
    (void)z;
    if (x == UINT64_MAX) return 33;
    *out = x + 1;
    return 0;
}
