"""
Matching engine for comparing biodatas and calculating compatibility scores.
Compares a primary biodata against secondary biodatas to find matches.
"""
import json
from pathlib import Path
from typing import Optional
from dataclasses import dataclass, field

from schemas import StructuredBiodata


@dataclass
class MatchScore:
    """Detailed match score between two biodatas."""
    primary_id: str
    secondary_id: str
    primary_name: str
    secondary_name: str

    # Category scores (0-100)
    education_score: float = 0.0
    career_score: float = 0.0
    family_score: float = 0.0
    values_score: float = 0.0
    lifestyle_score: float = 0.0
    interests_score: float = 0.0
    expectations_score: float = 0.0
    location_score: float = 0.0

    # Overall score
    overall_score: float = 0.0

    # Match status
    is_match: bool = True
    rejection_reason: Optional[str] = None

    # Detailed breakdown
    details: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "primary_id": self.primary_id,
            "secondary_id": self.secondary_id,
            "primary_name": self.primary_name,
            "secondary_name": self.secondary_name,
            "is_match": self.is_match,
            "rejection_reason": self.rejection_reason,
            "overall_score": round(self.overall_score, 1),
            "category_scores": {
                "education": round(self.education_score, 1),
                "career": round(self.career_score, 1),
                "family": round(self.family_score, 1),
                "values": round(self.values_score, 1),
                "lifestyle": round(self.lifestyle_score, 1),
                "interests": round(self.interests_score, 1),
                "expectations": round(self.expectations_score, 1),
                "location": round(self.location_score, 1),
            },
            "details": self.details
        }


class MatchingEngine:
    """Engine for matching biodatas based on compatibility."""

    # Category weights for overall score calculation
    DEFAULT_WEIGHTS = {
        "education": 15,
        "career": 15,
        "family": 10,
        "values": 20,
        "lifestyle": 15,
        "interests": 10,
        "expectations": 10,
        "location": 5,
    }

    def __init__(self, weights: Optional[dict] = None):
        """
        Initialize matching engine.

        Args:
            weights: Custom category weights (must sum to 100)
        """
        self.weights = weights or self.DEFAULT_WEIGHTS

    def match(
        self,
        primary: StructuredBiodata,
        secondary: StructuredBiodata
    ) -> MatchScore:
        """
        Calculate match score between primary and secondary biodata.

        Args:
            primary: The primary biodata (looking for match)
            secondary: The secondary biodata (potential match)

        Returns:
            MatchScore with detailed compatibility breakdown
        """
        score = MatchScore(
            primary_id=primary.id,
            secondary_id=secondary.id,
            primary_name=primary.basic.name or "Unknown",
            secondary_name=secondary.basic.name or "Unknown"
        )

        # Check gender compatibility first
        if not self._check_gender_compatibility(primary, secondary, score):
            return score

        # Calculate category scores
        score.education_score = self._score_education(primary, secondary, score)
        score.career_score = self._score_career(primary, secondary, score)
        score.family_score = self._score_family(primary, secondary, score)
        score.values_score = self._score_values(primary, secondary, score)
        score.lifestyle_score = self._score_lifestyle(primary, secondary, score)
        score.interests_score = self._score_interests(primary, secondary, score)
        score.expectations_score = self._score_expectations(primary, secondary, score)
        score.location_score = self._score_location(primary, secondary, score)

        # Calculate weighted overall score
        score.overall_score = (
            score.education_score * self.weights["education"] +
            score.career_score * self.weights["career"] +
            score.family_score * self.weights["family"] +
            score.values_score * self.weights["values"] +
            score.lifestyle_score * self.weights["lifestyle"] +
            score.interests_score * self.weights["interests"] +
            score.expectations_score * self.weights["expectations"] +
            score.location_score * self.weights["location"]
        ) / 100

        return score

    def _check_gender_compatibility(
        self,
        primary: StructuredBiodata,
        secondary: StructuredBiodata,
        score: MatchScore
    ) -> bool:
        """Check if genders are compatible (different genders = compatible)."""
        primary_gender = self._infer_gender(primary)
        secondary_gender = self._infer_gender(secondary)

        score.details["primary_gender"] = primary_gender
        score.details["secondary_gender"] = secondary_gender

        # If both genders are known and same, no match
        if primary_gender and secondary_gender:
            if primary_gender.lower() == secondary_gender.lower():
                score.is_match = False
                score.rejection_reason = f"Same gender: both are {primary_gender}"
                return False

        return True

    def _infer_gender(self, biodata: StructuredBiodata) -> Optional[str]:
        """Infer gender from biodata (explicit or from name/context)."""
        # Check explicit gender field
        if biodata.basic.gender:
            return biodata.basic.gender

        # Try to infer from common Indian name patterns
        name = (biodata.basic.name or "").lower()

        # Common female name endings/patterns
        female_indicators = ["priya", "anjali", "sneha", "pooja", "neha", "divya",
                          "kavita", "sunita", "anita", "meena", "lakshmi", "devi"]
        # Common male name endings/patterns
        male_indicators = ["kumar", "singh", "raj", "arun", "vijay", "ramesh",
                         "suresh", "mahesh", "ganesh", "krishna"]

        for indicator in female_indicators:
            if indicator in name:
                return "Female"

        for indicator in male_indicators:
            if indicator in name:
                return "Male"

        # Check text summaries for gender hints
        text = (biodata.basic.text_summary or "").lower()
        if "woman" in text or "girl" in text or "she " in text or "her " in text:
            return "Female"
        if "man" in text or "boy" in text or "he " in text or "his " in text:
            return "Male"

        return None

    def _score_education(
        self,
        primary: StructuredBiodata,
        secondary: StructuredBiodata,
        score: MatchScore
    ) -> float:
        """Score education compatibility (0-100)."""
        points = 0
        max_points = 0

        # Degree level matching
        degree_levels = {
            "phd": 5, "doctorate": 5,
            "mba": 4, "m.tech": 4, "m.s.": 4, "masters": 4, "post graduate": 4,
            "b.tech": 3, "b.e.": 3, "bachelor": 3, "graduate": 3,
            "diploma": 2,
            "high school": 1
        }

        p_degree = (primary.education.highest_degree or "").lower()
        s_degree = (secondary.education.highest_degree or "").lower()

        p_level = 0
        s_level = 0
        for deg, level in degree_levels.items():
            if deg in p_degree:
                p_level = max(p_level, level)
            if deg in s_degree:
                s_level = max(s_level, level)

        max_points += 40
        if p_level and s_level:
            # Higher score if levels are close
            diff = abs(p_level - s_level)
            points += max(0, 40 - diff * 10)

        # Field of study similarity
        max_points += 30
        p_field = (primary.education.field_of_study or "").lower()
        s_field = (secondary.education.field_of_study or "").lower()
        if p_field and s_field:
            if p_field == s_field:
                points += 30
            elif self._has_common_words(p_field, s_field):
                points += 20

        # Institution prestige (IIT, IIM, NIT, etc.)
        max_points += 30
        prestige_keywords = ["iit", "iim", "nit", "bits", "iisc", "aiims", "harvard", "stanford", "mit"]
        p_inst = (primary.education.institution or "").lower()
        s_inst = (secondary.education.institution or "").lower()

        p_prestige = any(k in p_inst for k in prestige_keywords)
        s_prestige = any(k in s_inst for k in prestige_keywords)

        if p_prestige and s_prestige:
            points += 30
        elif p_prestige or s_prestige:
            points += 15
        else:
            points += 20  # Both regular institutions

        score.details["education"] = {
            "primary_degree": primary.education.highest_degree,
            "secondary_degree": secondary.education.highest_degree,
            "primary_field": primary.education.field_of_study,
            "secondary_field": secondary.education.field_of_study
        }

        return (points / max_points * 100) if max_points > 0 else 50

    def _score_career(
        self,
        primary: StructuredBiodata,
        secondary: StructuredBiodata,
        score: MatchScore
    ) -> float:
        """Score career compatibility (0-100)."""
        points = 0
        max_points = 0

        # Profession compatibility
        max_points += 40
        p_prof = (primary.career.profession or "").lower()
        s_prof = (secondary.career.profession or "").lower()

        professional_keywords = ["engineer", "doctor", "manager", "analyst", "developer",
                                "consultant", "architect", "scientist", "professor"]

        p_is_professional = any(k in p_prof for k in professional_keywords)
        s_is_professional = any(k in s_prof for k in professional_keywords)

        if p_is_professional and s_is_professional:
            points += 40
        elif p_is_professional or s_is_professional:
            points += 25
        else:
            points += 30

        # Company type matching
        max_points += 30
        p_type = (primary.career.company_type or "").lower()
        s_type = (secondary.career.company_type or "").lower()

        if p_type and s_type:
            if p_type == s_type:
                points += 30
            elif "mnc" in p_type or "mnc" in s_type:
                points += 20
        else:
            points += 15

        # Income compatibility (if both have income info)
        max_points += 30
        # Just give moderate score if both are working
        if primary.career.company or secondary.career.company:
            points += 25

        score.details["career"] = {
            "primary_profession": primary.career.profession,
            "secondary_profession": secondary.career.profession,
            "primary_company": primary.career.company,
            "secondary_company": secondary.career.company
        }

        return (points / max_points * 100) if max_points > 0 else 50

    def _score_family(
        self,
        primary: StructuredBiodata,
        secondary: StructuredBiodata,
        score: MatchScore
    ) -> float:
        """Score family background compatibility (0-100)."""
        points = 0
        max_points = 0

        # Family type compatibility
        max_points += 40
        p_type = (primary.family.family_type or "").lower()
        s_type = (secondary.family.family_type or "").lower()

        if p_type and s_type:
            if p_type == s_type:
                points += 40
            else:
                points += 20  # Different but not incompatible
        else:
            points += 30

        # Family values compatibility
        max_points += 60
        p_values = (primary.family.family_values or "").lower()
        s_values = (secondary.family.family_values or "").lower()

        if p_values and s_values:
            if p_values == s_values:
                points += 60
            elif "moderate" in p_values or "moderate" in s_values:
                points += 45  # Moderate is compatible with both
            else:
                points += 20  # Traditional vs Liberal
        else:
            points += 40

        score.details["family"] = {
            "primary_type": primary.family.family_type,
            "secondary_type": secondary.family.family_type,
            "primary_values": primary.family.family_values,
            "secondary_values": secondary.family.family_values
        }

        return (points / max_points * 100) if max_points > 0 else 50

    def _score_values(
        self,
        primary: StructuredBiodata,
        secondary: StructuredBiodata,
        score: MatchScore
    ) -> float:
        """Score values/beliefs compatibility (0-100)."""
        points = 0
        max_points = 0

        # Religion matching
        max_points += 50
        p_religion = (primary.values.religion or "").lower()
        s_religion = (secondary.values.religion or "").lower()

        if p_religion and s_religion:
            if p_religion == s_religion:
                points += 50
            else:
                points += 10  # Different religions
        else:
            points += 30

        # Caste compatibility (if specified)
        max_points += 30
        p_caste = (primary.values.caste or "").lower()
        s_caste = (secondary.values.caste or "").lower()

        if p_caste and s_caste:
            if p_caste == s_caste:
                points += 30
            elif self._has_common_words(p_caste, s_caste):
                points += 20
            else:
                points += 10
        else:
            points += 25  # Caste not specified

        # Spiritual outlook
        max_points += 20
        points += 15  # Moderate score by default

        score.details["values"] = {
            "primary_religion": primary.values.religion,
            "secondary_religion": secondary.values.religion,
            "primary_caste": primary.values.caste,
            "secondary_caste": secondary.values.caste
        }

        return (points / max_points * 100) if max_points > 0 else 50

    def _score_lifestyle(
        self,
        primary: StructuredBiodata,
        secondary: StructuredBiodata,
        score: MatchScore
    ) -> float:
        """Score lifestyle compatibility (0-100)."""
        points = 0
        max_points = 0

        # Diet compatibility
        max_points += 40
        p_diet = (primary.lifestyle.diet or "").lower()
        s_diet = (secondary.lifestyle.diet or "").lower()

        if p_diet and s_diet:
            if p_diet == s_diet:
                points += 40
            elif "vegetarian" in p_diet and "vegetarian" in s_diet:
                points += 35
            elif "non" in p_diet and "non" in s_diet:
                points += 35
            else:
                points += 15  # Veg/Non-veg mismatch
        else:
            points += 30

        # Drinking compatibility
        max_points += 30
        p_drink = (primary.lifestyle.drinking or "").lower()
        s_drink = (secondary.lifestyle.drinking or "").lower()

        if p_drink and s_drink:
            if p_drink == s_drink:
                points += 30
            elif "no" in p_drink and "no" in s_drink:
                points += 30
            elif "occasional" in p_drink or "occasional" in s_drink:
                points += 20
            else:
                points += 10
        else:
            points += 20

        # Smoking compatibility
        max_points += 30
        p_smoke = (primary.lifestyle.smoking or "").lower()
        s_smoke = (secondary.lifestyle.smoking or "").lower()

        if p_smoke and s_smoke:
            if "no" in p_smoke and "no" in s_smoke:
                points += 30
            elif p_smoke == s_smoke:
                points += 25
            else:
                points += 10
        else:
            points += 20

        score.details["lifestyle"] = {
            "primary_diet": primary.lifestyle.diet,
            "secondary_diet": secondary.lifestyle.diet,
            "primary_drinking": primary.lifestyle.drinking,
            "secondary_drinking": secondary.lifestyle.drinking
        }

        return (points / max_points * 100) if max_points > 0 else 50

    def _score_interests(
        self,
        primary: StructuredBiodata,
        secondary: StructuredBiodata,
        score: MatchScore
    ) -> float:
        """Score interests/hobbies compatibility (0-100)."""
        # Combine all interests
        p_interests = set(
            [h.lower() for h in primary.interests.hobbies] +
            [i.lower() for i in primary.interests.interests] +
            [s.lower() for s in primary.interests.sports]
        )
        s_interests = set(
            [h.lower() for h in secondary.interests.hobbies] +
            [i.lower() for i in secondary.interests.interests] +
            [s.lower() for s in secondary.interests.sports]
        )

        if not p_interests or not s_interests:
            return 50  # Default score if no interests specified

        # Calculate overlap
        common = p_interests & s_interests
        total = p_interests | s_interests

        overlap_ratio = len(common) / len(total) if total else 0

        # Also check for similar interests (not exact match)
        similarity_bonus = 0
        for p in p_interests:
            for s in s_interests:
                if p != s and (p in s or s in p or self._has_common_words(p, s)):
                    similarity_bonus += 5

        base_score = overlap_ratio * 70 + 30  # Minimum 30, max 100
        final_score = min(100, base_score + similarity_bonus)

        score.details["interests"] = {
            "primary_hobbies": list(primary.interests.hobbies)[:5],
            "secondary_hobbies": list(secondary.interests.hobbies)[:5],
            "common_interests": list(common)[:5]
        }

        return final_score

    def _score_expectations(
        self,
        primary: StructuredBiodata,
        secondary: StructuredBiodata,
        score: MatchScore
    ) -> float:
        """Score how well secondary matches primary's expectations (0-100)."""
        points = 0
        max_points = 0

        # Age expectation
        max_points += 30
        exp_age = primary.expectations.age_range or ""
        actual_age = secondary.basic.age

        if exp_age and actual_age:
            # Parse age range like "28-33"
            try:
                if "-" in exp_age:
                    min_age, max_age = map(int, exp_age.replace(" ", "").split("-")[:2])
                    if min_age <= actual_age <= max_age:
                        points += 30
                    elif abs(actual_age - min_age) <= 2 or abs(actual_age - max_age) <= 2:
                        points += 20
                    else:
                        points += 5
            except (ValueError, IndexError):
                points += 20
        else:
            points += 20

        # Education preference
        max_points += 25
        exp_edu = (primary.expectations.education_preference or "").lower()
        actual_edu = (secondary.education.highest_degree or "").lower()

        if exp_edu and actual_edu:
            if any(word in actual_edu for word in exp_edu.split()):
                points += 25
            elif "post graduate" in exp_edu and any(d in actual_edu for d in ["mba", "m.tech", "m.s", "master"]):
                points += 25
            else:
                points += 10
        else:
            points += 15

        # Profession preference
        max_points += 25
        exp_prof = (primary.expectations.profession_preference or "").lower()
        actual_prof = (secondary.career.profession or "").lower()

        if exp_prof and actual_prof:
            if self._has_common_words(exp_prof, actual_prof):
                points += 25
            elif "well-settled" in exp_prof or "professional" in exp_prof:
                points += 20  # Most professionals qualify
            else:
                points += 10
        else:
            points += 15

        # Location preference
        max_points += 20
        exp_loc = (primary.expectations.location_preference or "").lower()
        actual_loc = (secondary.basic.location_city or "").lower()

        if exp_loc and actual_loc:
            if actual_loc in exp_loc or self._has_common_words(exp_loc, actual_loc):
                points += 20
            else:
                points += 5
        else:
            points += 15

        score.details["expectations"] = {
            "expected_age": primary.expectations.age_range,
            "actual_age": secondary.basic.age,
            "expected_education": primary.expectations.education_preference,
            "actual_education": secondary.education.highest_degree
        }

        return (points / max_points * 100) if max_points > 0 else 50

    def _score_location(
        self,
        primary: StructuredBiodata,
        secondary: StructuredBiodata,
        score: MatchScore
    ) -> float:
        """Score location compatibility (0-100)."""
        p_city = (primary.basic.location_city or "").lower()
        s_city = (secondary.basic.location_city or "").lower()
        p_state = (primary.basic.location_state or "").lower()
        s_state = (secondary.basic.location_state or "").lower()

        if p_city and s_city:
            if p_city == s_city:
                return 100
            elif p_state and s_state and p_state == s_state:
                return 70
            else:
                # Both in metro cities?
                metros = ["bangalore", "mumbai", "delhi", "chennai", "hyderabad", "pune", "kolkata"]
                if p_city in metros and s_city in metros:
                    return 60
                return 40

        return 50  # Unknown locations

    def _has_common_words(self, text1: str, text2: str) -> bool:
        """Check if two texts share meaningful common words."""
        stopwords = {"the", "a", "an", "and", "or", "in", "of", "to", "for", "with", "at"}
        words1 = set(text1.lower().split()) - stopwords
        words2 = set(text2.lower().split()) - stopwords
        return bool(words1 & words2)

    def match_all(
        self,
        primary: StructuredBiodata,
        secondaries: list[StructuredBiodata]
    ) -> list[MatchScore]:
        """
        Match primary biodata against all secondaries.

        Returns:
            List of MatchScore sorted by overall_score (descending)
        """
        scores = []
        for secondary in secondaries:
            if secondary.id != primary.id:  # Don't match with self
                score = self.match(primary, secondary)
                scores.append(score)

        # Sort by match status first, then by score
        scores.sort(key=lambda s: (s.is_match, s.overall_score), reverse=True)
        return scores


def load_biodatas(json_path: str) -> list[StructuredBiodata]:
    """Load biodatas from extracted JSON file."""
    with open(json_path) as f:
        data = json.load(f)

    return [StructuredBiodata(**profile) for profile in data["profiles"]]


def main():
    """CLI interface for matching biodatas."""
    import argparse

    parser = argparse.ArgumentParser(description="Match biodatas for compatibility")
    parser.add_argument(
        "biodatas_json",
        help="Path to extracted biodatas JSON file"
    )
    parser.add_argument(
        "--primary",
        help="ID of primary biodata (default: first profile)"
    )
    parser.add_argument(
        "--output",
        default="./output/matches.json",
        help="Output file for match results"
    )
    parser.add_argument(
        "--min-score",
        type=float,
        default=0,
        help="Minimum match score to include (0-100)"
    )

    args = parser.parse_args()

    # Load biodatas
    print(f"Loading biodatas from {args.biodatas_json}...")
    biodatas = load_biodatas(args.biodatas_json)
    print(f"Loaded {len(biodatas)} profiles")

    # Select primary
    if args.primary:
        primary = next((b for b in biodatas if b.id == args.primary), None)
        if not primary:
            print(f"Error: Primary ID '{args.primary}' not found")
            return
    else:
        primary = biodatas[0]

    print(f"\nPrimary profile: {primary.basic.name} ({primary.id})")

    # Run matching
    engine = MatchingEngine()
    secondaries = [b for b in biodatas if b.id != primary.id]

    print(f"Matching against {len(secondaries)} profiles...")
    matches = engine.match_all(primary, secondaries)

    # Filter by minimum score
    if args.min_score > 0:
        matches = [m for m in matches if m.overall_score >= args.min_score]

    # Display results
    print("\n" + "=" * 60)
    print("MATCH RESULTS")
    print("=" * 60)

    for match in matches:
        status = "MATCH" if match.is_match else "NO MATCH"
        print(f"\n{match.secondary_name} ({match.secondary_id})")
        print(f"  Status: {status}")
        if match.rejection_reason:
            print(f"  Reason: {match.rejection_reason}")
        else:
            print(f"  Overall Score: {match.overall_score:.1f}%")
            print(f"  Category Scores:")
            print(f"    Education: {match.education_score:.0f}%  Career: {match.career_score:.0f}%")
            print(f"    Family: {match.family_score:.0f}%  Values: {match.values_score:.0f}%")
            print(f"    Lifestyle: {match.lifestyle_score:.0f}%  Interests: {match.interests_score:.0f}%")
            print(f"    Expectations: {match.expectations_score:.0f}%  Location: {match.location_score:.0f}%")

    # Save results
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    results = {
        "primary": {
            "id": primary.id,
            "name": primary.basic.name
        },
        "matches": [m.to_dict() for m in matches]
    }

    with open(output_path, "w") as f:
        json.dump(results, f, indent=2)

    print(f"\nResults saved to {output_path}")


if __name__ == "__main__":
    main()