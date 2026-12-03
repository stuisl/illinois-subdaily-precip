"""
Screening-Values (ASOS)
Removes isolated hourly values above 3 inches with no rain in the hour before or after.
"""
from common import screen_spikes

__all__ = ["screen_spikes"]
