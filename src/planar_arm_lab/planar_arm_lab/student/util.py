import math


def angleToIdx(angles, offsets, granularity):
    if granularity <= 0 or len(angles) != len(offsets):
        raise ValueError("Invalid grid specification")
    result = []
    for angle, offset in zip(angles, offsets):
        raw = (angle - offset) / granularity
        if not math.isfinite(raw) or not math.isclose(raw, round(raw), abs_tol=1e-8):
            raise ValueError("Angle does not lie on the grid")
        result.append(round(raw))
    return tuple(result)


def idxToAngle(index, offsets, granularity):
    return tuple(i * granularity + offset for i, offset in zip(index, offsets))


def isValueInBetween(valueRange, target):
    return min(valueRange) <= target <= max(valueRange)
