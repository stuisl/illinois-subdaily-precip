"""
Locate-Events (ASOS)
Calculates rolling sums for all 17 durations using 75% completeness, and records the top
three separate events at each station, with flags for missing data before each window.
"""
import settings
from common import top_events


def locate_station_events(hourly, station):
    return top_events(hourly, station, n_events=settings.EVENTS_PER_STATION)
