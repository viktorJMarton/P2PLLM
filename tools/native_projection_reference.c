/* WORK-0003 local clear synthetic comparator. No network or cryptography. */
#define _POSIX_C_SOURCE 200809L
#include <stddef.h>
#include <stdint.h>
#include <time.h>

static int supported(size_t depth, size_t width) {
    return (depth == 64 && width == 128) || (depth == 256 && width == 512);
}

/*
 * Inputs are signed bytes, so even -128 * -128 summed 256 times is
 * 4,194,304, inside int32_t. The Python fixture contract excludes -128.
 * Buffers must hold depth, depth*width and width elements, respectively,
 * and must not overlap. This is a local benchmark helper, not a peer API.
 */
__attribute__((noinline))
int projection_run(size_t depth, size_t width, const int8_t *input,
                   const int8_t *weight, int32_t *output) {
    if (!supported(depth, width) || !input || !weight || !output)
        return -1;

    for (size_t j = 0; j < width; ++j)
        output[j] = 0;
    for (size_t i = 0; i < depth; ++i) {
        const int8_t *row = weight + i * width;
        const int32_t a = input[i];
        for (size_t j = 0; j < width; ++j)
            output[j] += a * (int32_t) row[j];
    }
    return 0;
}

/*
 * Benchmark a fixed resident matrix. Force an externally visible read of
 * one output per call; the full pre/post result is checked in Python.
 */
int projection_time_batch(size_t depth, size_t width, const int8_t *input,
                          const int8_t *weight, int32_t *output, uint64_t *ns) {
    enum { REPETITIONS = 512 };
    struct timespec begin, end;
    volatile uint32_t witness = 0;

    if (!supported(depth, width) || !input || !weight || !output || !ns)
        return -1;
    if (clock_gettime(CLOCK_MONOTONIC, &begin) != 0)
        return -1;
    for (size_t i = 0; i < REPETITIONS; ++i) {
        if (projection_run(depth, width, input, weight, output) != 0)
            return -1;
        witness ^= (uint32_t) output[i % width];
    }
    if (clock_gettime(CLOCK_MONOTONIC, &end) != 0)
        return -1;
    int64_t elapsed = ((int64_t) end.tv_sec - (int64_t) begin.tv_sec) * 1000000000
        + ((int64_t) end.tv_nsec - (int64_t) begin.tv_nsec);
    if (elapsed <= 0)
        return -1;
    *ns = (uint64_t) elapsed;
    return 0;
}
