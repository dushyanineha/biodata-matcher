"""
Pydantic schemas for structured biodata representation.
"""
from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum


class MaritalStatus(str, Enum):
    NEVER_MARRIED = "Never Married"
    DIVORCED = "Divorced"
    WIDOWED = "Widowed"
    AWAITING_DIVORCE = "Awaiting Divorce"


class Diet(str, Enum):
    VEGETARIAN = "Vegetarian"
    NON_VEGETARIAN = "Non-Vegetarian"
    EGGETARIAN = "Eggetarian"
    VEGAN = "Vegan"
    JAIN = "Jain"


class BasicInfo(BaseModel):
    name: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    height: Optional[str] = None
    weight: Optional[str] = None
    marital_status: Optional[str] = None
    location_city: Optional[str] = None
    location_state: Optional[str] = None
    location_country: Optional[str] = Field(default="India")
    mother_tongue: Optional[str] = None
    text_summary: str = Field(description="Natural language summary of basic info")


class Education(BaseModel):
    highest_degree: Optional[str] = None
    field_of_study: Optional[str] = None
    institution: Optional[str] = None
    additional_qualifications: list[str] = Field(default_factory=list)
    text_summary: str = Field(description="Natural language summary of education")


class Career(BaseModel):
    profession: Optional[str] = None
    designation: Optional[str] = None
    company: Optional[str] = None
    company_type: Optional[str] = None  # MNC, Startup, Government, etc.
    income_range: Optional[str] = None
    work_location: Optional[str] = None
    years_of_experience: Optional[int] = None
    text_summary: str = Field(description="Natural language summary of career")


class FamilyBackground(BaseModel):
    family_type: Optional[str] = None  # Nuclear, Joint
    father_occupation: Optional[str] = None
    mother_occupation: Optional[str] = None
    siblings: Optional[str] = None
    family_status: Optional[str] = None  # Middle Class, Upper Middle, etc.
    family_values: Optional[str] = None  # Traditional, Moderate, Liberal
    native_place: Optional[str] = None
    text_summary: str = Field(description="Natural language summary of family")


class ValuesAndBeliefs(BaseModel):
    religion: Optional[str] = None
    caste: Optional[str] = None
    sub_caste: Optional[str] = None
    gothra: Optional[str] = None
    spiritual_outlook: Optional[str] = None
    religious_practices: Optional[str] = None
    text_summary: str = Field(description="Natural language summary of values/beliefs")


class Lifestyle(BaseModel):
    diet: Optional[str] = None
    drinking: Optional[str] = None  # No, Occasionally, Yes
    smoking: Optional[str] = None   # No, Occasionally, Yes
    fitness_habits: Optional[str] = None
    living_situation: Optional[str] = None
    text_summary: str = Field(description="Natural language summary of lifestyle")


class InterestsAndHobbies(BaseModel):
    hobbies: list[str] = Field(default_factory=list)
    interests: list[str] = Field(default_factory=list)
    sports: list[str] = Field(default_factory=list)
    music_preferences: list[str] = Field(default_factory=list)
    travel_interests: Optional[str] = None
    text_summary: str = Field(description="Natural language summary of interests")


class PartnerExpectations(BaseModel):
    age_range: Optional[str] = None
    height_range: Optional[str] = None
    education_preference: Optional[str] = None
    profession_preference: Optional[str] = None
    location_preference: Optional[str] = None
    caste_preference: Optional[str] = None
    other_expectations: Optional[str] = None
    text_summary: str = Field(description="Natural language summary of expectations")


class AstroDetails(BaseModel):
    """Astrological details for Kundli/Guna Milan matching."""
    rashi: Optional[str] = Field(default=None, description="Moon sign (e.g., Mesh/Aries, Vrishabh/Taurus)")
    nakshatra: Optional[str] = Field(default=None, description="Birth star (e.g., Ashwini, Bharani, Rohini)")
    nakshatra_pada: Optional[int] = Field(default=None, ge=1, le=4, description="Nakshatra quarter (1-4)")
    date_of_birth: Optional[str] = Field(default=None, description="Date of birth")
    time_of_birth: Optional[str] = Field(default=None, description="Time of birth")
    place_of_birth: Optional[str] = Field(default=None, description="Place of birth")
    manglik: Optional[str] = Field(default=None, description="Manglik status (Yes/No/Partial)")
    text_summary: str = Field(default="", description="Summary of astrological details")


class StructuredBiodata(BaseModel):
    """Complete structured biodata extracted from raw text/PDF."""

    id: str = Field(description="Unique identifier for this biodata")
    source_file: Optional[str] = Field(default=None, description="Original filename")

    basic: BasicInfo
    education: Education
    career: Career
    family: FamilyBackground
    values: ValuesAndBeliefs
    lifestyle: Lifestyle
    interests: InterestsAndHobbies
    expectations: PartnerExpectations
    astro: Optional[AstroDetails] = Field(default=None, description="Astrological details for Kundli matching")

    raw_text: Optional[str] = Field(default=None, description="Original extracted text")
    extraction_confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Confidence score of extraction (0-1)"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "id": "profile_001",
                "basic": {
                    "name": "Priya Sharma",
                    "age": 27,
                    "height": "5'4\"",
                    "text_summary": "27-year-old woman from Mumbai, 5'4\" tall"
                }
            }
        }
