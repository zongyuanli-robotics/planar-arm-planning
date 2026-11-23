"""Convert an untimed joint-space path into a simple velocity-limited trajectory."""

from __future__ import annotations

from dataclasses import dataclass

from .scene import Configuration, TrajectorySettings


@dataclass(frozen=True)
class TimedWaypoint:
    positions: Configuration
    time_from_start: float


def time_parameterize(
    path: list[Configuration], settings: TrajectorySettings
) -> list[TimedWaypoint]:
    if not path:
        raise ValueError("cannot parameterize an empty path")

    elapsed = settings.start_delay
    result = [TimedWaypoint(path[0], elapsed)]
    for previous, current in zip(path, path[1:]):
        travel_time = max(
            abs(current[index] - previous[index]) / settings.max_velocity[index]
            for index in range(2)
        )
        elapsed += max(travel_time, settings.minimum_segment_time)
        result.append(TimedWaypoint(current, elapsed))
    return result


def seconds_and_nanoseconds(seconds: float) -> tuple[int, int]:
    if seconds < 0.0:
        raise ValueError("duration cannot be negative")
    whole_seconds = int(seconds)
    nanoseconds = round((seconds - whole_seconds) * 1_000_000_000)
    if nanoseconds == 1_000_000_000:
        whole_seconds += 1
        nanoseconds = 0
    return whole_seconds, nanoseconds
