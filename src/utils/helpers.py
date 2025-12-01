"""
Helper utility functions for EcoNavigator.

Provides common functions used across agents and tools.
"""

from typing import Tuple, Optional
import math


def format_co2(co2_kg: float, precision: int = 2) -> str:
    """
    Format CO2 emissions for human-readable display.

    Args:
        co2_kg: CO2 amount in kilograms
        precision: Decimal places to show

    Returns:
        Formatted string with units

    Example:
        >>> format_co2(12.5)
        '12.50 kg CO₂'
        >>> format_co2(0.250)
        '250.00 g CO₂'
        >>> format_co2(1500)
        '1.50 tonnes CO₂'
    """
    if co2_kg >= 1000:
        # Convert to tonnes
        tonnes = co2_kg / 1000
        return f"{tonnes:.{precision}f} tonnes CO₂"
    elif co2_kg < 1:
        # Convert to grams
        grams = co2_kg * 1000
        return f"{grams:.{precision}f} g CO₂"
    else:
        return f"{co2_kg:.{precision}f} kg CO₂"


def parse_coordinates(coord_str: str) -> Optional[Tuple[float, float]]:
    """
    Parse coordinate string to (latitude, longitude) tuple.

    Supports formats:
    - "lat,lon" (e.g., "0.3476,32.5825")
    - "lat, lon" (with space)
    - "(lat, lon)" (with parentheses)

    Args:
        coord_str: Coordinate string

    Returns:
        (latitude, longitude) tuple or None if invalid

    Example:
        >>> parse_coordinates("0.3476,32.5825")
        (0.3476, 32.5825)
        >>> parse_coordinates("(0.3476, 32.5825)")
        (0.3476, 32.5825)
    """
    try:
        # Remove parentheses and whitespace
        clean = coord_str.strip("()").replace(" ", "")
        parts = clean.split(",")

        if len(parts) != 2:
            return None

        lat = float(parts[0])
        lon = float(parts[1])

        # Validate ranges
        if not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
            return None

        return (lat, lon)

    except (ValueError, AttributeError):
        return None


def calculate_distance(
    coord1: Tuple[float, float],
    coord2: Tuple[float, float]
) -> float:
    """
    Calculate distance between two coordinates using Haversine formula.

    Args:
        coord1: (latitude, longitude) tuple for point 1
        coord2: (latitude, longitude) tuple for point 2

    Returns:
        Distance in kilometers

    Example:
        >>> # Distance from Kampala to Entebbe
        >>> kampala = (0.3476, 32.5825)
        >>> entebbe = (0.0639, 32.4435)
        >>> distance = calculate_distance(kampala, entebbe)
        >>> print(f"{distance:.1f} km")
        35.2 km
    """
    lat1, lon1 = coord1
    lat2, lon2 = coord2

    # Convert to radians
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)

    # Haversine formula
    a = (
        math.sin(delta_lat / 2) ** 2 +
        math.cos(lat1_rad) * math.cos(lat2_rad) *
        math.sin(delta_lon / 2) ** 2
    )
    c = 2 * math.asin(math.sqrt(a))

    # Earth's radius in kilometers
    earth_radius = 6371

    return earth_radius * c


def percentage_reduction(original: float, new: float) -> float:
    """
    Calculate percentage reduction.

    Args:
        original: Original value
        new: New value

    Returns:
        Percentage reduction (positive if reduced, negative if increased)

    Example:
        >>> percentage_reduction(100, 75)
        25.0
        >>> percentage_reduction(50, 60)
        -20.0
    """
    if original == 0:
        return 0.0

    return ((original - new) / original) * 100


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """
    Truncate text to maximum length.

    Args:
        text: Text to truncate
        max_length: Maximum length
        suffix: Suffix to add if truncated

    Returns:
        Truncated text

    Example:
        >>> truncate_text("This is a very long sentence that needs truncating", 20)
        'This is a very lo...'
    """
    if len(text) <= max_length:
        return text

    return text[:max_length - len(suffix)] + suffix
