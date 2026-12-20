#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "spans.h"

typedef unsigned leaf(uint64_t, uint64_t, uint64_t, uint64_t *);
extern leaf previous_copy, candidate_copy, hand_copy, clang_copy;
extern leaf previous_inc, candidate_inc, hand_inc, clang_inc;

typedef struct {
    const char *name;
    leaf *fn;
    const unsigned char *bytes;
    size_t length;
} fixture;

#define FIX(v, op) {#v, v##_##op, bytes_##v##_##op, sizeof(bytes_##v##_##op)}
#define GROUP(op) FIX(previous, op), FIX(candidate, op), FIX(hand, op), FIX(clang, op)
static const fixture targets[] = {GROUP(copy), GROUP(inc)};
static _Alignas(64) uint64_t word;

enum { COPY, INCREMENT, OVERFLOW, CASES };
enum { N = 4, ROUNDS = 24, WARM = 16384, CALLS = 1000000 };
static const char *cases[] = {"copy", "increment", "overflow"};
static const unsigned order[N][N] = {
    {0, 1, 3, 2}, {2, 3, 1, 0}, {1, 2, 0, 3}, {3, 0, 2, 1}
};

static void require(int ok, const char *message) {
    if (!ok) {
        fprintf(stderr, "%s\n", message);
        exit(EXIT_FAILURE);
    }
}

static void preflight(void) {
    static const uint64_t inputs[] = {
        0, 1, 127, 128, UINT32_MAX, UINT64_C(1) << 63, UINT64_MAX - 1, UINT64_MAX
    };
    const uint64_t sentinel = UINT64_C(0x921fca768e043b5d);
    for (int i = 0; i < 2 * N; ++i) {
        const fixture *f = &targets[i];
        require(((uintptr_t)f->fn & 63) == 0, "Unaligned entry");
        require(!memcmp((const void *)f->fn, f->bytes, f->length), "Linked bytes differ");
        for (int j = 0; j < i; ++j)
            require(f->fn != targets[j].fn, "Folded entries");
        for (size_t j = 0; j < sizeof(inputs) / sizeof(*inputs); ++j) {
            uint64_t x = inputs[j];
            int inc = i >= N, overflow = inc && x == UINT64_MAX;
            word = sentinel;
            unsigned status = f->fn(x, ~x, 42, &word);
            require(status == (overflow ? 33u : 0u), "Incorrect status");
            require(word == (overflow ? sentinel : x + inc), "Incorrect output");
        }
    }
}

// One common indirect call site. Feed the previous output into the next call.
__attribute__((noinline)) static unsigned chain(leaf *fn, unsigned n) {
    unsigned sum = 0;
    for (unsigned i = 0; i < n; ++i)
        sum += fn(word, 0, 0, &word);
    return sum;
}

static long long sample(leaf *fn, unsigned test) {
    const uint64_t initial = test == OVERFLOW ? UINT64_MAX : 17;
    LARGE_INTEGER start, stop;
    word = initial;
    chain(fn, WARM);
    word = initial;
    require(QueryPerformanceCounter(&start), "Counter failed");
    unsigned sum = chain(fn, CALLS);
    require(QueryPerformanceCounter(&stop), "Counter failed");
    require(sum == (test == OVERFLOW ? 33u * CALLS : 0), "Incorrect status sum");
    require(word == (test == INCREMENT ? initial + CALLS : initial), "Incorrect final word");
    require(stop.QuadPart > start.QuadPart, "Invalid elapsed time");
    return stop.QuadPart - start.QuadPart;
}

int main(void) {
    LARGE_INTEGER frequency;
    DWORD_PTR mask, system;
    require(QueryPerformanceFrequency(&frequency), "Frequency unavailable");
    require(GetProcessAffinityMask(GetCurrentProcess(), &mask, &system) && mask,
            "Process affinity unavailable");
    DWORD_PTR selected = mask & (0 - mask);
    DWORD_PTR previous = SetThreadAffinityMask(GetCurrentThread(), selected);
    require(previous != 0, "Thread affinity unavailable");
    preflight();
    static long long ticks[ROUNDS][CASES][N];
    for (unsigned r = 0; r < ROUNDS; ++r) {
        for (unsigned k = 0; k < CASES; ++k) {
            unsigned test = (r + k) % CASES;
            for (unsigned pos = 0; pos < N; ++pos) {
                const fixture *f = &targets[(test != COPY) * N + order[r % N][pos]];
                ticks[r][k][pos] = sample(f->fn, test);
            }
        }
    }
    require(SetThreadAffinityMask(GetCurrentThread(), previous) != 0, "Affinity restore failed");
    puts("round,case,position,variant,bytes,calls,affinity_mask,qpc_hz,ticks");
    for (unsigned r = 0; r < ROUNDS; ++r) {
        for (unsigned k = 0; k < CASES; ++k) {
            unsigned test = (r + k) % CASES;
            for (unsigned pos = 0; pos < N; ++pos) {
                const fixture *f = &targets[(test != COPY) * N + order[r % N][pos]];
                printf("%u,%s,%u,%s,%zu,%d,%llu,%lld,%lld\n", r + 1, cases[test],
                       pos + 1, f->name, f->length, CALLS, (unsigned long long)selected,
                       frequency.QuadPart, ticks[r][k][pos]);
            }
        }
    }
    return 0;
}
