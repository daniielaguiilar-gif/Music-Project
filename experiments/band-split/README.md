# Complementary FIR band-splitting experiment

Run `node experiments/band-split/checks.mjs`. Same functions were executed in the JavaScript sandbox before commit. Six check groups passed. At 48 kHz, 257 taps yield 128 samples of group delay (about 2.67 ms); complete convolution includes tails. Summing unmodified bands reconstructs the delayed input to floating-point tolerance (1.1102230246251565e-16). Tone fixtures at 200, 2500 and 10000 Hz predominantly land in their intended bands with crossovers at 1000 and 5000 Hz. Independent high-band gain tested, not compression.

Uses differences of equal-length windowed-sinc lowpasses and a complementary delayed residual. Flat summed reconstruction does not imply brick-wall isolation. No listening, streaming, real-time timing, mobile, stereo, plugin, dynamic crossover, compressor, file I/O or latency compensation tests. Naive direct convolution is for evidence only, not a production audio callback. Production algorithm selection remains open.
