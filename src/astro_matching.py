"""
Kundli/Ashtakoot Guna Milan - 36 Gunas Matching System

Traditional Hindu astrological compatibility matching based on:
- Rashi (Moon Sign)
- Nakshatra (Birth Star)

The 8 Kootas (Ashtakoot) with maximum points:
1. Varna (Caste/Spiritual) - 1 point
2. Vashya (Dominance/Control) - 2 points
3. Tara (Birth Star compatibility) - 3 points
4. Yoni (Sexual/Physical compatibility) - 4 points
5. Graha Maitri (Planetary friendship) - 5 points
6. Gana (Temperament) - 6 points
7. Bhakoot (Love/Relationship) - 7 points
8. Nadi (Health/Genes) - 8 points

Total: 36 points
Minimum recommended for marriage: 18 points
"""

from dataclasses import dataclass
from typing import Optional, Tuple
from enum import Enum
from datetime import datetime
import re

# Optional imports for astronomical calculations
try:
    import swisseph as swe
    SWISSEPH_AVAILABLE = True
except ImportError:
    SWISSEPH_AVAILABLE = False

try:
    from geopy.geocoders import Nominatim
    from geopy.exc import GeocoderTimedOut, GeocoderServiceError
    GEOPY_AVAILABLE = True
except ImportError:
    GEOPY_AVAILABLE = False


# ============================================================================
# NAKSHATRA DATA
# ============================================================================

# All 27 Nakshatras in order
NAKSHATRAS = [
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra",
    "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni", "Uttara Phalguni",
    "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha",
    "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana", "Dhanishta", "Shatabhisha",
    "Purva Bhadrapada", "Uttara Bhadrapada", "Revati"
]

# Alternative spellings/names for Nakshatras
NAKSHATRA_ALIASES = {
    "ashwini": "Ashwini", "aswini": "Ashwini",
    "bharani": "Bharani",
    "krittika": "Krittika", "kritika": "Krittika", "karthikai": "Krittika",
    "rohini": "Rohini",
    "mrigashira": "Mrigashira", "mrigasira": "Mrigashira", "mrigashirsha": "Mrigashira",
    "ardra": "Ardra", "arudra": "Ardra", "thiruvathirai": "Ardra",
    "punarvasu": "Punarvasu",
    "pushya": "Pushya", "pushyami": "Pushya", "poosam": "Pushya",
    "ashlesha": "Ashlesha", "aslesha": "Ashlesha", "ayilyam": "Ashlesha",
    "magha": "Magha", "makha": "Magha",
    "purva phalguni": "Purva Phalguni", "poorvaphalguni": "Purva Phalguni", "pubba": "Purva Phalguni",
    "uttara phalguni": "Uttara Phalguni", "uttaraphalguni": "Uttara Phalguni", "uttara": "Uttara Phalguni",
    "hasta": "Hasta",
    "chitra": "Chitra", "chitta": "Chitra",
    "swati": "Swati", "swathi": "Swati",
    "vishakha": "Vishakha", "visakha": "Vishakha",
    "anuradha": "Anuradha",
    "jyeshtha": "Jyeshtha", "jyeshta": "Jyeshtha", "kettai": "Jyeshtha",
    "mula": "Mula", "moola": "Mula",
    "purva ashadha": "Purva Ashadha", "poorvashadha": "Purva Ashadha", "pooradam": "Purva Ashadha",
    "uttara ashadha": "Uttara Ashadha", "uttarashadha": "Uttara Ashadha", "uthradam": "Uttara Ashadha",
    "shravana": "Shravana", "sravana": "Shravana", "thiruvonam": "Shravana",
    "dhanishta": "Dhanishta", "dhanishtha": "Dhanishta", "avittam": "Dhanishta",
    "shatabhisha": "Shatabhisha", "shatabisha": "Shatabhisha", "sadayam": "Shatabhisha",
    "purva bhadrapada": "Purva Bhadrapada", "poorvabhadra": "Purva Bhadrapada", "poorattathi": "Purva Bhadrapada",
    "uttara bhadrapada": "Uttara Bhadrapada", "uttarabhadra": "Uttara Bhadrapada", "uthrattathi": "Uttara Bhadrapada",
    "revati": "Revati"
}

# Nakshatra to Rashi mapping (which Rashi each Nakshatra belongs to)
NAKSHATRA_TO_RASHI = {
    "Ashwini": "Mesh", "Bharani": "Mesh", "Krittika": "Mesh",  # Krittika spans Mesh-Vrishabh
    "Rohini": "Vrishabh", "Mrigashira": "Vrishabh",  # Mrigashira spans Vrishabh-Mithun
    "Ardra": "Mithun", "Punarvasu": "Mithun",  # Punarvasu spans Mithun-Kark
    "Pushya": "Kark", "Ashlesha": "Kark",
    "Magha": "Simha", "Purva Phalguni": "Simha", "Uttara Phalguni": "Simha",  # Uttara spans Simha-Kanya
    "Hasta": "Kanya", "Chitra": "Kanya",  # Chitra spans Kanya-Tula
    "Swati": "Tula", "Vishakha": "Tula",  # Vishakha spans Tula-Vrishchik
    "Anuradha": "Vrishchik", "Jyeshtha": "Vrishchik",
    "Mula": "Dhanu", "Purva Ashadha": "Dhanu", "Uttara Ashadha": "Dhanu",  # Uttara spans Dhanu-Makar
    "Shravana": "Makar", "Dhanishta": "Makar",  # Dhanishta spans Makar-Kumbh
    "Shatabhisha": "Kumbh", "Purva Bhadrapada": "Kumbh",  # Purva Bhadra spans Kumbh-Meen
    "Uttara Bhadrapada": "Meen", "Revati": "Meen"
}


# ============================================================================
# RASHI (MOON SIGN) DATA
# ============================================================================

# All 12 Rashis in order
RASHIS = [
    "Mesh", "Vrishabh", "Mithun", "Kark", "Simha", "Kanya",
    "Tula", "Vrishchik", "Dhanu", "Makar", "Kumbh", "Meen"
]

# English names for Rashis
RASHI_ENGLISH = {
    "Mesh": "Aries", "Vrishabh": "Taurus", "Mithun": "Gemini",
    "Kark": "Cancer", "Simha": "Leo", "Kanya": "Virgo",
    "Tula": "Libra", "Vrishchik": "Scorpio", "Dhanu": "Sagittarius",
    "Makar": "Capricorn", "Kumbh": "Aquarius", "Meen": "Pisces"
}

# Reverse mapping
ENGLISH_TO_RASHI = {v.lower(): k for k, v in RASHI_ENGLISH.items()}

# Rashi aliases for normalization
RASHI_ALIASES = {
    # Hindi names
    "mesh": "Mesh", "mesha": "Mesh", "aries": "Mesh",
    "vrishabh": "Vrishabh", "vrishabha": "Vrishabh", "taurus": "Vrishabh",
    "mithun": "Mithun", "mithuna": "Mithun", "gemini": "Mithun",
    "kark": "Kark", "karka": "Kark", "karkata": "Kark", "cancer": "Kark",
    "simha": "Simha", "singh": "Simha", "leo": "Simha",
    "kanya": "Kanya", "virgo": "Kanya",
    "tula": "Tula", "thula": "Tula", "libra": "Tula",
    "vrishchik": "Vrishchik", "vrischika": "Vrishchik", "scorpio": "Vrishchik",
    "dhanu": "Dhanu", "dhanus": "Dhanu", "sagittarius": "Dhanu",
    "makar": "Makar", "makara": "Makar", "capricorn": "Makar",
    "kumbh": "Kumbh", "kumbha": "Kumbh", "aquarius": "Kumbh",
    "meen": "Meen", "meena": "Meen", "pisces": "Meen"
}


# ============================================================================
# KOOTA DATA TABLES
# ============================================================================

# 1. VARNA (Caste/Spiritual Development) - Max 1 point
# Brahmin > Kshatriya > Vaishya > Shudra
RASHI_VARNA = {
    "Kark": "Brahmin", "Vrishchik": "Brahmin", "Meen": "Brahmin",  # Water signs
    "Mesh": "Kshatriya", "Simha": "Kshatriya", "Dhanu": "Kshatriya",  # Fire signs
    "Vrishabh": "Vaishya", "Kanya": "Vaishya", "Makar": "Vaishya",  # Earth signs
    "Mithun": "Shudra", "Tula": "Shudra", "Kumbh": "Shudra"  # Air signs
}
VARNA_ORDER = ["Brahmin", "Kshatriya", "Vaishya", "Shudra"]

# 2. VASHYA (Dominance/Control) - Max 2 points
RASHI_VASHYA = {
    "Mesh": "Chatushpad", "Vrishabh": "Chatushpad",  # Quadruped
    "Simha": "Vanchar",  # Wild/Forest
    "Kark": "Jalchar", "Meen": "Jalchar",  # Water creatures
    "Mithun": "Nara", "Kanya": "Nara", "Tula": "Nara",
    "Kumbh": "Nara", "Dhanu": "Nara",  # Human (Dhanu is half-human)
    "Vrishchik": "Keeta",  # Insect
    "Makar": "Jalchar"  # Part water creature
}

# Vashya compatibility matrix
VASHYA_POINTS = {
    ("Nara", "Nara"): 2, ("Nara", "Jalchar"): 2, ("Nara", "Chatushpad"): 1,
    ("Chatushpad", "Chatushpad"): 2, ("Chatushpad", "Nara"): 1, ("Chatushpad", "Vanchar"): 0,
    ("Jalchar", "Jalchar"): 2, ("Jalchar", "Nara"): 2, ("Jalchar", "Chatushpad"): 1,
    ("Vanchar", "Vanchar"): 2, ("Vanchar", "Chatushpad"): 0, ("Vanchar", "Nara"): 1,
    ("Keeta", "Keeta"): 2, ("Keeta", "Nara"): 1, ("Keeta", "Vanchar"): 1
}

# 3. TARA (Birth Star) - Max 3 points
# Calculated based on Nakshatra positions (9 Taras, cyclic)
# Points: 3 if Tara is 1,2,4,6,8,9; 1.5 if Tara is 3,5,7; 0 if bad

# 4. YONI (Sexual/Physical compatibility) - Max 4 points
NAKSHATRA_YONI = {
    "Ashwini": "Horse", "Shatabhisha": "Horse",
    "Bharani": "Elephant", "Revati": "Elephant",
    "Krittika": "Sheep", "Pushya": "Sheep",
    "Rohini": "Serpent", "Mrigashira": "Serpent",
    "Ardra": "Dog", "Mula": "Dog",
    "Punarvasu": "Cat", "Ashlesha": "Cat",
    "Magha": "Rat", "Purva Phalguni": "Rat",
    "Uttara Phalguni": "Cow", "Uttara Bhadrapada": "Cow",
    "Hasta": "Buffalo", "Swati": "Buffalo",
    "Chitra": "Tiger", "Vishakha": "Tiger",
    "Anuradha": "Deer", "Jyeshtha": "Deer",
    "Purva Ashadha": "Monkey", "Shravana": "Monkey",
    "Uttara Ashadha": "Mongoose", "Dhanishta": "Lion",
    "Purva Bhadrapada": "Lion"
}

# Yoni enemies (0 points)
YONI_ENEMIES = {
    ("Horse", "Buffalo"), ("Elephant", "Lion"), ("Sheep", "Monkey"),
    ("Serpent", "Mongoose"), ("Dog", "Deer"), ("Cat", "Rat"),
    ("Cow", "Tiger")
}

# 5. GRAHA MAITRI (Planetary Friendship) - Max 5 points
RASHI_LORD = {
    "Mesh": "Mars", "Vrishabh": "Venus", "Mithun": "Mercury",
    "Kark": "Moon", "Simha": "Sun", "Kanya": "Mercury",
    "Tula": "Venus", "Vrishchik": "Mars", "Dhanu": "Jupiter",
    "Makar": "Saturn", "Kumbh": "Saturn", "Meen": "Jupiter"
}

# Planetary friendships
PLANET_FRIENDS = {
    "Sun": ["Moon", "Mars", "Jupiter"],
    "Moon": ["Sun", "Mercury"],
    "Mars": ["Sun", "Moon", "Jupiter"],
    "Mercury": ["Sun", "Venus"],
    "Jupiter": ["Sun", "Moon", "Mars"],
    "Venus": ["Mercury", "Saturn"],
    "Saturn": ["Mercury", "Venus"]
}
PLANET_ENEMIES = {
    "Sun": ["Venus", "Saturn"],
    "Moon": [],
    "Mars": ["Mercury"],
    "Mercury": ["Moon"],
    "Jupiter": ["Mercury", "Venus"],
    "Venus": ["Sun", "Moon"],
    "Saturn": ["Sun", "Moon", "Mars"]
}

# 6. GANA (Temperament) - Max 6 points
NAKSHATRA_GANA = {
    "Ashwini": "Deva", "Mrigashira": "Deva", "Punarvasu": "Deva",
    "Pushya": "Deva", "Hasta": "Deva", "Swati": "Deva",
    "Anuradha": "Deva", "Shravana": "Deva", "Revati": "Deva",
    "Bharani": "Manushya", "Rohini": "Manushya", "Ardra": "Manushya",
    "Purva Phalguni": "Manushya", "Uttara Phalguni": "Manushya",
    "Purva Ashadha": "Manushya", "Uttara Ashadha": "Manushya",
    "Purva Bhadrapada": "Manushya", "Uttara Bhadrapada": "Manushya",
    "Krittika": "Rakshasa", "Ashlesha": "Rakshasa", "Magha": "Rakshasa",
    "Chitra": "Rakshasa", "Vishakha": "Rakshasa", "Jyeshtha": "Rakshasa",
    "Mula": "Rakshasa", "Dhanishta": "Rakshasa", "Shatabhisha": "Rakshasa"
}

# Gana compatibility
GANA_POINTS = {
    ("Deva", "Deva"): 6, ("Deva", "Manushya"): 6, ("Deva", "Rakshasa"): 1,
    ("Manushya", "Deva"): 5, ("Manushya", "Manushya"): 6, ("Manushya", "Rakshasa"): 0,
    ("Rakshasa", "Deva"): 1, ("Rakshasa", "Manushya"): 0, ("Rakshasa", "Rakshasa"): 6
}

# 7. BHAKOOT (Love/Relationship) - Max 7 points
# Based on Rashi positions (1st to 12th)
# Bad combinations: 6-8, 9-5, 2-12 (0 points)

# 8. NADI (Health/Genes) - Max 8 points
NAKSHATRA_NADI = {
    "Ashwini": "Aadi", "Ardra": "Aadi", "Punarvasu": "Aadi",
    "Uttara Phalguni": "Aadi", "Hasta": "Aadi", "Jyeshtha": "Aadi",
    "Mula": "Aadi", "Shatabhisha": "Aadi", "Purva Bhadrapada": "Aadi",
    "Bharani": "Madhya", "Mrigashira": "Madhya", "Pushya": "Madhya",
    "Purva Phalguni": "Madhya", "Chitra": "Madhya", "Anuradha": "Madhya",
    "Purva Ashadha": "Madhya", "Dhanishta": "Madhya", "Uttara Bhadrapada": "Madhya",
    "Krittika": "Antya", "Rohini": "Antya", "Ashlesha": "Antya",
    "Magha": "Antya", "Swati": "Antya", "Vishakha": "Antya",
    "Uttara Ashadha": "Antya", "Shravana": "Antya", "Revati": "Antya"
}


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def normalize_nakshatra(nakshatra: Optional[str]) -> Optional[str]:
    """Normalize nakshatra name to standard form."""
    if not nakshatra:
        return None

    nakshatra_lower = nakshatra.strip().lower()

    # Check direct match first
    for standard in NAKSHATRAS:
        if standard.lower() == nakshatra_lower:
            return standard

    # Check aliases
    if nakshatra_lower in NAKSHATRA_ALIASES:
        return NAKSHATRA_ALIASES[nakshatra_lower]

    # Partial match
    for standard in NAKSHATRAS:
        if nakshatra_lower in standard.lower() or standard.lower() in nakshatra_lower:
            return standard

    return None


def normalize_rashi(rashi: Optional[str]) -> Optional[str]:
    """Normalize rashi name to standard form."""
    if not rashi:
        return None

    rashi_lower = rashi.strip().lower()

    # Check direct match
    for standard in RASHIS:
        if standard.lower() == rashi_lower:
            return standard

    # Check aliases
    if rashi_lower in RASHI_ALIASES:
        return RASHI_ALIASES[rashi_lower]

    # Check English names
    if rashi_lower in ENGLISH_TO_RASHI:
        return ENGLISH_TO_RASHI[rashi_lower]

    return None


def get_rashi_from_nakshatra(nakshatra: str) -> Optional[str]:
    """Get Rashi from Nakshatra."""
    norm_nakshatra = normalize_nakshatra(nakshatra)
    if norm_nakshatra and norm_nakshatra in NAKSHATRA_TO_RASHI:
        return NAKSHATRA_TO_RASHI[norm_nakshatra]
    return None


def get_nakshatra_index(nakshatra: str) -> int:
    """Get 0-based index of nakshatra."""
    norm = normalize_nakshatra(nakshatra)
    if norm and norm in NAKSHATRAS:
        return NAKSHATRAS.index(norm)
    return -1


def get_rashi_index(rashi: str) -> int:
    """Get 0-based index of rashi."""
    norm = normalize_rashi(rashi)
    if norm and norm in RASHIS:
        return RASHIS.index(norm)
    return -1


# ============================================================================
# BIRTH DETAILS TO RASHI/NAKSHATRA CALCULATION
# ============================================================================

# Lahiri Ayanamsa for Vedic astrology (sidereal zodiac)
LAHIRI_AYANAMSA = swe.SIDM_LAHIRI if SWISSEPH_AVAILABLE else None

# Nakshatra span in degrees (360/27 = 13.333... degrees per nakshatra)
NAKSHATRA_SPAN = 360.0 / 27.0

# Rashi span in degrees (30 degrees per rashi)
RASHI_SPAN = 30.0


def _geocode_place(place: str) -> Optional[Tuple[float, float]]:
    """
    Convert place name to latitude/longitude coordinates.

    Args:
        place: Place name (e.g., "Mumbai, India" or "Delhi")

    Returns:
        Tuple of (latitude, longitude) or None if geocoding fails
    """
    if not GEOPY_AVAILABLE:
        return None

    try:
        geolocator = Nominatim(user_agent="biodata_matcher_astro")
        # Add India if not specified for better results
        search_place = place
        if "india" not in place.lower():
            search_place = f"{place}, India"

        location = geolocator.geocode(search_place, timeout=10)
        if location:
            return (location.latitude, location.longitude)

        # Try without India suffix
        location = geolocator.geocode(place, timeout=10)
        if location:
            return (location.latitude, location.longitude)

    except (GeocoderTimedOut, GeocoderServiceError):
        pass

    return None


def _parse_date(date_str: str) -> Optional[Tuple[int, int, int]]:
    """
    Parse date string into (year, month, day).

    Supports formats like:
    - "15/03/1995", "15-03-1995", "15.03.1995"
    - "March 15, 1995", "15 March 1995"
    - "1995-03-15" (ISO format)
    """
    if not date_str:
        return None

    date_str = date_str.strip()

    # Try various date formats
    formats = [
        "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y",  # DD/MM/YYYY
        "%Y-%m-%d", "%Y/%m/%d",              # YYYY-MM-DD (ISO)
        "%d %B %Y", "%d %b %Y",              # 15 March 1995
        "%B %d, %Y", "%b %d, %Y",            # March 15, 1995
        "%d-%B-%Y", "%d-%b-%Y",              # 15-March-1995
    ]

    for fmt in formats:
        try:
            dt = datetime.strptime(date_str, fmt)
            return (dt.year, dt.month, dt.day)
        except ValueError:
            continue

    return None


def _parse_time(time_str: str) -> Optional[Tuple[int, int, int]]:
    """
    Parse time string into (hour, minute, second) in 24-hour format.

    Supports formats like:
    - "10:30", "10:30:00"
    - "10:30 AM", "10:30 PM"
    - "22:30"
    """
    if not time_str:
        return None

    time_str = time_str.strip().upper()

    # Handle AM/PM
    is_pm = "PM" in time_str
    is_am = "AM" in time_str
    time_str = time_str.replace("AM", "").replace("PM", "").strip()

    # Parse time components
    parts = re.split(r'[:\s]+', time_str)
    parts = [p for p in parts if p.isdigit()]

    if len(parts) < 2:
        return None

    try:
        hour = int(parts[0])
        minute = int(parts[1])
        second = int(parts[2]) if len(parts) > 2 else 0

        # Convert to 24-hour format
        if is_pm and hour < 12:
            hour += 12
        elif is_am and hour == 12:
            hour = 0

        return (hour, minute, second)
    except (ValueError, IndexError):
        return None


def _calculate_julian_day(year: int, month: int, day: int,
                          hour: int = 0, minute: int = 0, second: int = 0,
                          timezone_offset: float = 5.5) -> float:
    """
    Calculate Julian Day number for given date/time.

    Args:
        year, month, day: Date components
        hour, minute, second: Time components (local time)
        timezone_offset: Hours offset from UTC (default 5.5 for IST)

    Returns:
        Julian Day number
    """
    # Convert local time to UT
    decimal_hour = hour + minute / 60.0 + second / 3600.0
    ut_hour = decimal_hour - timezone_offset

    # Adjust date if UT goes to previous/next day
    if ut_hour < 0:
        ut_hour += 24
        day -= 1
    elif ut_hour >= 24:
        ut_hour -= 24
        day += 1

    if SWISSEPH_AVAILABLE:
        return swe.julday(year, month, day, ut_hour)

    # Fallback Julian Day calculation if swisseph not available
    if month <= 2:
        year -= 1
        month += 12

    a = int(year / 100)
    b = 2 - a + int(a / 4)

    jd = int(365.25 * (year + 4716)) + int(30.6001 * (month + 1)) + day + b - 1524.5 + ut_hour / 24.0
    return jd


def calculate_moon_position(date_str: str, time_str: str, place_str: str,
                           timezone_offset: float = 5.5) -> Optional[Tuple[float, str, str, int]]:
    """
    Calculate Moon's sidereal longitude and derive Rashi/Nakshatra.

    Args:
        date_str: Date of birth (various formats supported)
        time_str: Time of birth (various formats supported)
        place_str: Place of birth (for geocoding)
        timezone_offset: Hours offset from UTC (default 5.5 for IST)

    Returns:
        Tuple of (moon_longitude, rashi, nakshatra, pada) or None if calculation fails
    """
    if not SWISSEPH_AVAILABLE:
        return None

    # Parse date
    date_parts = _parse_date(date_str)
    if not date_parts:
        return None
    year, month, day = date_parts

    # Parse time
    time_parts = _parse_time(time_str)
    if not time_parts:
        return None
    hour, minute, second = time_parts

    # Get coordinates (optional - used for more accurate calculation)
    lat, lon = 0.0, 0.0
    coords = _geocode_place(place_str) if place_str else None
    if coords:
        lat, lon = coords
        # Adjust timezone based on longitude if needed (rough approximation)
        # Each 15 degrees of longitude = 1 hour
        # timezone_offset = lon / 15.0  # Uncomment for auto timezone

    try:
        # Calculate Julian Day
        jd = _calculate_julian_day(year, month, day, hour, minute, second, timezone_offset)

        # Set Lahiri ayanamsa for Vedic/sidereal calculation
        swe.set_sid_mode(swe.SIDM_LAHIRI)

        # Calculate Moon position (sidereal)
        # swe.MOON = 1
        moon_pos = swe.calc_ut(jd, swe.MOON, swe.FLG_SIDEREAL | swe.FLG_SWIEPH)

        # moon_pos[0][0] is the sidereal longitude
        moon_longitude = moon_pos[0][0]

        # Ensure longitude is in 0-360 range
        moon_longitude = moon_longitude % 360.0

        # Calculate Rashi (0-11 index, each rashi is 30 degrees)
        rashi_index = int(moon_longitude / RASHI_SPAN)
        rashi = RASHIS[rashi_index]

        # Calculate Nakshatra (0-26 index, each nakshatra is 13.333... degrees)
        nakshatra_index = int(moon_longitude / NAKSHATRA_SPAN)
        nakshatra = NAKSHATRAS[nakshatra_index]

        # Calculate Pada (1-4, each nakshatra has 4 padas of 3.333... degrees each)
        pada_span = NAKSHATRA_SPAN / 4.0
        position_in_nakshatra = moon_longitude % NAKSHATRA_SPAN
        pada = int(position_in_nakshatra / pada_span) + 1

        return (moon_longitude, rashi, nakshatra, pada)

    except Exception:
        return None


def get_astro_from_birth_details(date_of_birth: Optional[str],
                                  time_of_birth: Optional[str],
                                  place_of_birth: Optional[str]) -> Optional[dict]:
    """
    Calculate Rashi and Nakshatra from birth details.

    Args:
        date_of_birth: Date of birth string
        time_of_birth: Time of birth string
        place_of_birth: Place of birth string

    Returns:
        Dictionary with 'rashi', 'nakshatra', 'nakshatra_pada' or None if calculation fails
    """
    if not date_of_birth or not time_of_birth:
        return None

    if not SWISSEPH_AVAILABLE:
        return None

    result = calculate_moon_position(
        date_str=date_of_birth,
        time_str=time_of_birth,
        place_str=place_of_birth or ""
    )

    if result:
        _, rashi, nakshatra, pada = result
        return {
            "rashi": rashi,
            "nakshatra": nakshatra,
            "nakshatra_pada": pada
        }

    return None


# ============================================================================
# KOOTA CALCULATION FUNCTIONS
# ============================================================================

def calculate_varna(rashi1: str, rashi2: str) -> Tuple[int, str]:
    """
    Calculate Varna Koota (Max 1 point).
    Boy's varna should be >= Girl's varna.
    """
    r1 = normalize_rashi(rashi1)
    r2 = normalize_rashi(rashi2)

    if not r1 or not r2:
        return 0, "Rashi not available"

    v1 = RASHI_VARNA.get(r1)
    v2 = RASHI_VARNA.get(r2)

    if not v1 or not v2:
        return 0, "Varna not determined"

    idx1 = VARNA_ORDER.index(v1)
    idx2 = VARNA_ORDER.index(v2)

    # Boy's varna should be same or higher (lower index)
    if idx1 <= idx2:
        return 1, f"{v1} & {v2} - Compatible"
    else:
        return 0, f"{v1} & {v2} - Boy's varna lower"


def calculate_vashya(rashi1: str, rashi2: str) -> Tuple[int, str]:
    """Calculate Vashya Koota (Max 2 points)."""
    r1 = normalize_rashi(rashi1)
    r2 = normalize_rashi(rashi2)

    if not r1 or not r2:
        return 0, "Rashi not available"

    v1 = RASHI_VASHYA.get(r1)
    v2 = RASHI_VASHYA.get(r2)

    if not v1 or not v2:
        return 1, "Vashya not determined, default score"

    # Check both combinations
    points = VASHYA_POINTS.get((v1, v2), VASHYA_POINTS.get((v2, v1), 1))

    return points, f"{v1} & {v2}"


def calculate_tara(nakshatra1: str, nakshatra2: str) -> Tuple[float, str]:
    """
    Calculate Tara Koota (Max 3 points).
    Based on count from girl's nakshatra to boy's nakshatra.
    """
    n1 = normalize_nakshatra(nakshatra1)
    n2 = normalize_nakshatra(nakshatra2)

    if not n1 or not n2:
        return 0, "Nakshatra not available"

    idx1 = get_nakshatra_index(n1)
    idx2 = get_nakshatra_index(n2)

    if idx1 < 0 or idx2 < 0:
        return 0, "Invalid nakshatra"

    # Count from girl's nakshatra to boy's
    count = ((idx1 - idx2) % 27) + 1
    tara = ((count - 1) % 9) + 1

    # Taras 1,2,4,6,8,9 are good (3 points)
    # Taras 3,5,7 are moderate (1.5 points)
    good_taras = [1, 2, 4, 6, 8, 9]

    if tara in good_taras:
        return 3, f"Tara {tara} - Auspicious"
    else:
        return 1.5, f"Tara {tara} - Moderate"


def calculate_yoni(nakshatra1: str, nakshatra2: str) -> Tuple[int, str]:
    """Calculate Yoni Koota (Max 4 points)."""
    n1 = normalize_nakshatra(nakshatra1)
    n2 = normalize_nakshatra(nakshatra2)

    if not n1 or not n2:
        return 0, "Nakshatra not available"

    y1 = NAKSHATRA_YONI.get(n1)
    y2 = NAKSHATRA_YONI.get(n2)

    if not y1 or not y2:
        return 2, "Yoni not determined"

    # Same yoni = 4 points
    if y1 == y2:
        return 4, f"Same Yoni ({y1}) - Excellent"

    # Enemy yonis = 0 points
    if (y1, y2) in YONI_ENEMIES or (y2, y1) in YONI_ENEMIES:
        return 0, f"{y1} & {y2} - Enemy Yonis"

    # Friendly = 3, Neutral = 2
    return 2, f"{y1} & {y2} - Neutral"


def calculate_graha_maitri(rashi1: str, rashi2: str) -> Tuple[int, str]:
    """Calculate Graha Maitri Koota (Max 5 points)."""
    r1 = normalize_rashi(rashi1)
    r2 = normalize_rashi(rashi2)

    if not r1 or not r2:
        return 0, "Rashi not available"

    lord1 = RASHI_LORD.get(r1)
    lord2 = RASHI_LORD.get(r2)

    if not lord1 or not lord2:
        return 2, "Lords not determined"

    # Same lord = 5 points
    if lord1 == lord2:
        return 5, f"Same lord ({lord1}) - Excellent"

    # Both friends = 5 points
    friends1 = PLANET_FRIENDS.get(lord1, [])
    friends2 = PLANET_FRIENDS.get(lord2, [])
    enemies1 = PLANET_ENEMIES.get(lord1, [])
    enemies2 = PLANET_ENEMIES.get(lord2, [])

    if lord2 in friends1 and lord1 in friends2:
        return 5, f"{lord1} & {lord2} - Mutual friends"

    # One friend, one neutral = 4
    if lord2 in friends1 or lord1 in friends2:
        return 4, f"{lord1} & {lord2} - One-sided friendship"

    # Both enemies = 0
    if lord2 in enemies1 and lord1 in enemies2:
        return 0, f"{lord1} & {lord2} - Mutual enemies"

    # One enemy = 1
    if lord2 in enemies1 or lord1 in enemies2:
        return 1, f"{lord1} & {lord2} - One-sided enmity"

    # Neutral = 3
    return 3, f"{lord1} & {lord2} - Neutral"


def calculate_gana(nakshatra1: str, nakshatra2: str) -> Tuple[int, str]:
    """Calculate Gana Koota (Max 6 points)."""
    n1 = normalize_nakshatra(nakshatra1)
    n2 = normalize_nakshatra(nakshatra2)

    if not n1 or not n2:
        return 0, "Nakshatra not available"

    g1 = NAKSHATRA_GANA.get(n1)
    g2 = NAKSHATRA_GANA.get(n2)

    if not g1 or not g2:
        return 3, "Gana not determined"

    points = GANA_POINTS.get((g1, g2), 3)

    if points >= 5:
        return points, f"{g1} & {g2} - Compatible"
    elif points >= 1:
        return points, f"{g1} & {g2} - Moderate"
    else:
        return points, f"{g1} & {g2} - Incompatible (Gana Dosha)"


def calculate_bhakoot(rashi1: str, rashi2: str) -> Tuple[int, str]:
    """
    Calculate Bhakoot Koota (Max 7 points).
    Bad combinations: 6-8, 9-5, 2-12 positions.
    """
    r1 = normalize_rashi(rashi1)
    r2 = normalize_rashi(rashi2)

    if not r1 or not r2:
        return 0, "Rashi not available"

    idx1 = get_rashi_index(r1)
    idx2 = get_rashi_index(r2)

    if idx1 < 0 or idx2 < 0:
        return 0, "Invalid rashi"

    # Calculate position from each other
    pos1_to_2 = ((idx2 - idx1) % 12) + 1
    pos2_to_1 = ((idx1 - idx2) % 12) + 1

    # Bad combinations: 6-8, 9-5, 2-12
    bad_combos = [(6, 8), (8, 6), (9, 5), (5, 9), (2, 12), (12, 2)]

    if (pos1_to_2, pos2_to_1) in bad_combos:
        return 0, f"Position {pos1_to_2}-{pos2_to_1} - Bhakoot Dosha"

    return 7, f"Position {pos1_to_2}-{pos2_to_1} - Compatible"


def calculate_nadi(nakshatra1: str, nakshatra2: str) -> Tuple[int, str]:
    """
    Calculate Nadi Koota (Max 8 points).
    Same Nadi = Nadi Dosha (0 points) - Health/genetic concerns.
    """
    n1 = normalize_nakshatra(nakshatra1)
    n2 = normalize_nakshatra(nakshatra2)

    if not n1 or not n2:
        return 0, "Nakshatra not available"

    nadi1 = NAKSHATRA_NADI.get(n1)
    nadi2 = NAKSHATRA_NADI.get(n2)

    if not nadi1 or not nadi2:
        return 4, "Nadi not determined"

    if nadi1 == nadi2:
        return 0, f"Same Nadi ({nadi1}) - Nadi Dosha ⚠️"

    return 8, f"{nadi1} & {nadi2} - Different Nadis ✓"


# ============================================================================
# MAIN GUNA MILAN CALCULATION
# ============================================================================

@dataclass
class KootaResult:
    """Result for a single Koota."""
    name: str
    points: float
    max_points: int
    description: str


@dataclass
class GunaMilanResult:
    """Complete Guna Milan result."""
    total_points: float
    max_points: int = 36
    kootas: list = None
    is_compatible: bool = False
    compatibility_level: str = ""
    warnings: list = None

    def __post_init__(self):
        if self.kootas is None:
            self.kootas = []
        if self.warnings is None:
            self.warnings = []

        # Determine compatibility level
        if self.total_points >= 28:
            self.is_compatible = True
            self.compatibility_level = "Excellent Match"
        elif self.total_points >= 21:
            self.is_compatible = True
            self.compatibility_level = "Very Good Match"
        elif self.total_points >= 18:
            self.is_compatible = True
            self.compatibility_level = "Good Match"
        elif self.total_points >= 14:
            self.is_compatible = False
            self.compatibility_level = "Average (Consult astrologer)"
        else:
            self.is_compatible = False
            self.compatibility_level = "Not Recommended"

    def to_dict(self) -> dict:
        return {
            "total_points": self.total_points,
            "max_points": self.max_points,
            "percentage": round(self.total_points / self.max_points * 100, 1),
            "is_compatible": self.is_compatible,
            "compatibility_level": self.compatibility_level,
            "kootas": [
                {
                    "name": k.name,
                    "points": k.points,
                    "max_points": k.max_points,
                    "description": k.description
                }
                for k in self.kootas
            ],
            "warnings": self.warnings
        }


def calculate_guna_milan(
    rashi1: Optional[str],
    nakshatra1: Optional[str],
    rashi2: Optional[str],
    nakshatra2: Optional[str]
) -> Optional[GunaMilanResult]:
    """
    Calculate complete Guna Milan (36 points) between two people.

    Args:
        rashi1: Person 1's Rashi (Moon sign)
        nakshatra1: Person 1's Nakshatra (Birth star)
        rashi2: Person 2's Rashi
        nakshatra2: Person 2's Nakshatra

    Returns:
        GunaMilanResult or None if insufficient data
    """
    # Try to derive rashi from nakshatra if not provided
    if not rashi1 and nakshatra1:
        rashi1 = get_rashi_from_nakshatra(nakshatra1)
    if not rashi2 and nakshatra2:
        rashi2 = get_rashi_from_nakshatra(nakshatra2)

    # Need at least rashi for both to calculate
    if not rashi1 or not rashi2:
        return None

    kootas = []
    warnings = []
    total = 0

    # 1. Varna (1 point)
    points, desc = calculate_varna(rashi1, rashi2)
    kootas.append(KootaResult("Varna", points, 1, desc))
    total += points

    # 2. Vashya (2 points)
    points, desc = calculate_vashya(rashi1, rashi2)
    kootas.append(KootaResult("Vashya", points, 2, desc))
    total += points

    # 3. Tara (3 points) - needs nakshatra
    if nakshatra1 and nakshatra2:
        points, desc = calculate_tara(nakshatra1, nakshatra2)
        kootas.append(KootaResult("Tara", points, 3, desc))
        total += points
    else:
        kootas.append(KootaResult("Tara", 0, 3, "Nakshatra not available"))
        warnings.append("Tara cannot be calculated without Nakshatra")

    # 4. Yoni (4 points) - needs nakshatra
    if nakshatra1 and nakshatra2:
        points, desc = calculate_yoni(nakshatra1, nakshatra2)
        kootas.append(KootaResult("Yoni", points, 4, desc))
        total += points
        if points == 0:
            warnings.append("Yoni Dosha: Physical compatibility concerns")
    else:
        kootas.append(KootaResult("Yoni", 0, 4, "Nakshatra not available"))

    # 5. Graha Maitri (5 points)
    points, desc = calculate_graha_maitri(rashi1, rashi2)
    kootas.append(KootaResult("Graha Maitri", points, 5, desc))
    total += points

    # 6. Gana (6 points) - needs nakshatra
    if nakshatra1 and nakshatra2:
        points, desc = calculate_gana(nakshatra1, nakshatra2)
        kootas.append(KootaResult("Gana", points, 6, desc))
        total += points
        if points == 0:
            warnings.append("Gana Dosha: Temperament mismatch")
    else:
        kootas.append(KootaResult("Gana", 0, 6, "Nakshatra not available"))

    # 7. Bhakoot (7 points)
    points, desc = calculate_bhakoot(rashi1, rashi2)
    kootas.append(KootaResult("Bhakoot", points, 7, desc))
    total += points
    if points == 0:
        warnings.append("Bhakoot Dosha: Relationship/financial concerns")

    # 8. Nadi (8 points) - needs nakshatra
    if nakshatra1 and nakshatra2:
        points, desc = calculate_nadi(nakshatra1, nakshatra2)
        kootas.append(KootaResult("Nadi", points, 8, desc))
        total += points
        if points == 0:
            warnings.append("Nadi Dosha: Health/progeny concerns - consult astrologer")
    else:
        kootas.append(KootaResult("Nadi", 0, 8, "Nakshatra not available"))

    return GunaMilanResult(
        total_points=total,
        kootas=kootas,
        warnings=warnings
    )


# ============================================================================
# CONVENIENCE FUNCTION FOR BIODATA MATCHING
# ============================================================================

def _extract_astro_data(biodata) -> Tuple[Optional[str], Optional[str], bool]:
    """
    Extract or calculate rashi and nakshatra from biodata.

    Args:
        biodata: StructuredBiodata object

    Returns:
        Tuple of (rashi, nakshatra, was_calculated)
    """
    astro = getattr(biodata, 'astro', None)
    if not astro:
        return None, None, False

    rashi = astro.rashi
    nakshatra = astro.nakshatra

    # If rashi/nakshatra already present, return them
    if rashi and nakshatra:
        return rashi, nakshatra, False

    # Try to calculate from birth details if not present
    date_of_birth = getattr(astro, 'date_of_birth', None)
    time_of_birth = getattr(astro, 'time_of_birth', None)
    place_of_birth = getattr(astro, 'place_of_birth', None)

    if date_of_birth and time_of_birth:
        calculated = get_astro_from_birth_details(
            date_of_birth=date_of_birth,
            time_of_birth=time_of_birth,
            place_of_birth=place_of_birth
        )
        if calculated:
            # Use calculated values if original values are missing
            if not rashi:
                rashi = calculated.get('rashi')
            if not nakshatra:
                nakshatra = calculated.get('nakshatra')
            return rashi, nakshatra, True

    return rashi, nakshatra, False


def match_kundli(biodata1, biodata2) -> Optional[dict]:
    """
    Calculate Kundli match between two StructuredBiodata objects.

    If rashi/nakshatra are not present but date/time/place of birth are available,
    the function will attempt to calculate them using astronomical calculations.

    Args:
        biodata1: First biodata (typically the person seeking match)
        biodata2: Second biodata (potential match)

    Returns:
        Dictionary with Guna Milan results or None if astro data unavailable
    """
    # Extract or calculate astro data
    rashi1, nakshatra1, calculated1 = _extract_astro_data(biodata1)
    rashi2, nakshatra2, calculated2 = _extract_astro_data(biodata2)

    # Calculate Guna Milan
    result = calculate_guna_milan(rashi1, nakshatra1, rashi2, nakshatra2)

    if result:
        result_dict = result.to_dict()
        # Add info about calculated values
        result_dict["astro_calculated"] = {
            "person1": calculated1,
            "person2": calculated2
        }
        if calculated1 or calculated2:
            result_dict["warnings"].append(
                "Note: Some astrological data was calculated from birth details. "
                "For most accurate results, verify with a professional astrologer."
            )
        return result_dict

    return None


# ============================================================================
# CLI TEST
# ============================================================================

if __name__ == "__main__":
    # Test with sample data
    print("=" * 60)
    print("GUNA MILAN TEST")
    print("=" * 60)

    # Test case 1: Full data
    result = calculate_guna_milan(
        rashi1="Simha",  # Leo
        nakshatra1="Magha",
        rashi2="Meen",  # Pisces
        nakshatra2="Revati"
    )

    if result:
        print(f"\nTest 1: Simha/Magha + Meen/Revati")
        print(f"Total: {result.total_points}/{result.max_points} points")
        print(f"Compatibility: {result.compatibility_level}")
        print("\nKoota-wise breakdown:")
        for k in result.kootas:
            status = "✓" if k.points >= k.max_points * 0.5 else "✗"
            print(f"  {k.name}: {k.points}/{k.max_points} {status} - {k.description}")
        if result.warnings:
            print("\nWarnings:")
            for w in result.warnings:
                print(f"  ⚠️ {w}")

    # Test case 2: Only Rashi
    print("\n" + "=" * 60)
    result2 = calculate_guna_milan(
        rashi1="Kark",
        nakshatra1=None,
        rashi2="Vrishchik",
        nakshatra2=None
    )

    if result2:
        print(f"\nTest 2: Kark + Vrishchik (no nakshatra)")
        print(f"Total: {result2.total_points}/{result2.max_points} points")
        print(f"(Limited calculation - nakshatra needed for full analysis)")

    # Test case 3: Calculate from birth details
    print("\n" + "=" * 60)
    print("BIRTH DETAILS CALCULATION TEST")
    print("=" * 60)

    if SWISSEPH_AVAILABLE:
        astro_result = get_astro_from_birth_details(
            date_of_birth="15/03/1995",
            time_of_birth="10:30 AM",
            place_of_birth="Mumbai"
        )
        if astro_result:
            print(f"\nBirth: 15/03/1995 at 10:30 AM in Mumbai")
            print(f"Calculated Rashi: {astro_result['rashi']}")
            print(f"Calculated Nakshatra: {astro_result['nakshatra']}")
            print(f"Nakshatra Pada: {astro_result['nakshatra_pada']}")
        else:
            print("\nCould not calculate astro details from birth data")
    else:
        print("\nSwiss Ephemeris not available. Install with: pip install pyswisseph")
        print("Also install geopy for geocoding: pip install geopy")
