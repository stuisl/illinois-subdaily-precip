"""
Calc-Extremes (ICN)
Calculates rolling sums for all 17 durations. A window only counts if at least 75% of
its hours have data.
"""
from common import top_events


def calc_station_extremes(hourly, station):
    """Largest total for each duration at one station (one event per duration)."""
    return top_events(hourly, station, n_events=1)
