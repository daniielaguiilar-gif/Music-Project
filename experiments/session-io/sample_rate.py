"""Convert between the fixed arrangement clock and supported device clocks."""
TIMELINE_RATE = 48000
DEVICE_RATES = (44100, 48000)


def convert_frames(frames, source_rate, target_rate):
    return (frames * target_rate + source_rate // 2) // source_rate


def resample(samples, source_rate, target_rate):
    if source_rate == target_rate or not samples:
        return samples
    result = []
    for frame in range(max(1, convert_frames(len(samples), source_rate, target_rate))):
        index, fraction = divmod(frame * source_rate, target_rate)
        left = samples[min(index, len(samples) - 1)]
        right = samples[min(index + 1, len(samples) - 1)]
        result.append(left + (right - left) * fraction / target_rate)
    return result
