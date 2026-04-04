"""
Vector-based semantic matching using embeddings and FAISS.
Provides semantic similarity scoring for biodata matching.
"""
import os
import ssl
import httpx
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Handle corporate SSL certificates
ssl_context = ssl.create_default_context()
ssl_context.check_hostname = False
ssl_context.verify_mode = ssl.CERT_NONE

import json
import numpy as np
import faiss
from pathlib import Path
from typing import Optional
from dataclasses import dataclass
from openai import OpenAI

from schemas import StructuredBiodata
from astro_matching import match_kundli, calculate_guna_milan


@dataclass
class SemanticMatch:
    """Semantic match result between two biodatas."""
    primary_id: str
    secondary_id: str
    primary_name: str
    secondary_name: str

    # Semantic similarity scores (0-100)
    overall_semantic_score: float
    education_semantic: float
    career_semantic: float
    family_semantic: float
    values_semantic: float
    lifestyle_semantic: float
    interests_semantic: float
    expectations_semantic: float

    def to_dict(self) -> dict:
        return {
            "primary_id": self.primary_id,
            "secondary_id": self.secondary_id,
            "primary_name": self.primary_name,
            "secondary_name": self.secondary_name,
            "overall_semantic_score": round(self.overall_semantic_score, 1),
            "category_semantic_scores": {
                "education": round(self.education_semantic, 1),
                "career": round(self.career_semantic, 1),
                "family": round(self.family_semantic, 1),
                "values": round(self.values_semantic, 1),
                "lifestyle": round(self.lifestyle_semantic, 1),
                "interests": round(self.interests_semantic, 1),
                "expectations": round(self.expectations_semantic, 1),
            }
        }


class EmbeddingGenerator:
    """Generate embeddings for biodata text using OpenAI, Gemini, or Ollama."""

    def __init__(
        self,
        provider: str = "openai",
        model: Optional[str] = None
    ):
        """
        Initialize embedding generator.

        Args:
            provider: "openai", "ollama", or "gemini"
            model: Model name for embeddings
        """
        self.provider = provider.lower()

        if self.provider == "openai":
            self.model = model or "text-embedding-3-small"
            base_url = os.getenv("OPENAI_BASE_URL")

            # Create custom httpx client to handle SSL
            http_client = httpx.Client(verify=False)

            self.client = OpenAI(
                api_key=os.getenv("OPENAI_API_KEY"),
                base_url=base_url,
                http_client=http_client
            )
            self.embedding_dim = 1536  # text-embedding-3-small dimension
        elif self.provider == "ollama":
            self.model = model or "nomic-embed-text"
            base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")
            self.client = OpenAI(base_url=base_url, api_key="ollama")
            self.embedding_dim = 768  # nomic-embed-text dimension
        elif self.provider == "gemini":
            from google import genai
            from google.genai import types
            # SSL verify=False for corporate proxy compatibility
            http_client = httpx.Client(verify=False)
            http_options = types.HttpOptions(httpx_client=http_client)
            self.genai_client = genai.Client(
                api_key=os.getenv("GOOGLE_API_KEY"),
                http_options=http_options
            )
            self.model = model or "text-embedding-004"
            self.embedding_dim = 768  # Gemini embedding dimension
        else:
            raise ValueError(f"Unsupported provider: {provider}")

    def generate(self, text: str) -> np.ndarray:
        """
        Generate embedding for text.

        Args:
            text: Text to embed

        Returns:
            Numpy array of embedding
        """
        if not text or not text.strip():
            # Return zero vector for empty text
            return np.zeros(self.embedding_dim, dtype=np.float32)

        if self.provider == "gemini":
            result = self.genai_client.models.embed_content(
                model=self.model,
                contents=text[:8000]
            )
            embedding = np.array(result.embeddings[0].values, dtype=np.float32)
        else:
            response = self.client.embeddings.create(
                model=self.model,
                input=text[:8000]  # Truncate to model limit
            )
            embedding = np.array(response.data[0].embedding, dtype=np.float32)

        return embedding

    def generate_batch(self, texts: list[str]) -> np.ndarray:
        """
        Generate embeddings for multiple texts.

        Args:
            texts: List of texts to embed

        Returns:
            Numpy array of shape (n_texts, embedding_dim)
        """
        # Filter empty texts and track indices
        non_empty = [(i, t) for i, t in enumerate(texts) if t and t.strip()]

        if not non_empty:
            return np.zeros((len(texts), self.embedding_dim), dtype=np.float32)

        # Generate embeddings for non-empty texts
        indices, valid_texts = zip(*non_empty)

        # Build result array
        result = np.zeros((len(texts), self.embedding_dim), dtype=np.float32)

        if self.provider == "gemini":
            # Gemini batch embedding
            for i, text in zip(indices, valid_texts):
                emb_result = self.genai_client.models.embed_content(
                    model=self.model,
                    contents=text[:8000]
                )
                result[i] = np.array(emb_result.embeddings[0].values, dtype=np.float32)
        else:
            response = self.client.embeddings.create(
                model=self.model,
                input=[t[:8000] for t in valid_texts]
            )
            for i, emb_data in zip(indices, response.data):
                result[i] = np.array(emb_data.embedding, dtype=np.float32)

        return result


class BiodataEmbeddings:
    """Manage embeddings for biodatas with category-wise vectors."""

    CATEGORIES = ["education", "career", "family", "values", "lifestyle", "interests", "expectations"]

    def __init__(self, embedding_generator: EmbeddingGenerator):
        """
        Initialize biodata embeddings manager.

        Args:
            embedding_generator: Generator for creating embeddings
        """
        self.generator = embedding_generator
        self.embeddings: dict[str, dict[str, np.ndarray]] = {}
        self.biodata_ids: list[str] = []

    def _get_category_text(self, biodata: StructuredBiodata, category: str) -> str:
        """Extract text summary for a category."""
        category_map = {
            "education": biodata.education,
            "career": biodata.career,
            "family": biodata.family,
            "values": biodata.values,
            "lifestyle": biodata.lifestyle,
            "interests": biodata.interests,
            "expectations": biodata.expectations,
        }

        section = category_map.get(category)
        if section and hasattr(section, 'text_summary'):
            return section.text_summary or ""
        return ""

    def _get_full_text(self, biodata: StructuredBiodata) -> str:
        """Get combined text from all categories."""
        texts = []

        # Basic info
        if biodata.basic.text_summary:
            texts.append(f"Basic: {biodata.basic.text_summary}")

        # All categories
        for category in self.CATEGORIES:
            text = self._get_category_text(biodata, category)
            if text:
                texts.append(f"{category.title()}: {text}")

        return " | ".join(texts)

    def add_biodata(self, biodata: StructuredBiodata):
        """
        Generate and store embeddings for a biodata.

        Args:
            biodata: Biodata to embed
        """
        embeddings = {}

        # Generate category-wise embeddings
        for category in self.CATEGORIES:
            text = self._get_category_text(biodata, category)
            embeddings[category] = self.generator.generate(text)

        # Generate overall embedding
        full_text = self._get_full_text(biodata)
        embeddings["overall"] = self.generator.generate(full_text)

        self.embeddings[biodata.id] = embeddings
        if biodata.id not in self.biodata_ids:
            self.biodata_ids.append(biodata.id)

    def add_biodatas(self, biodatas: list[StructuredBiodata], show_progress: bool = True):
        """
        Generate and store embeddings for multiple biodatas.

        Args:
            biodatas: List of biodatas to embed
            show_progress: Show progress indicator
        """
        if show_progress:
            from tqdm import tqdm
            biodatas = tqdm(biodatas, desc="Generating embeddings")

        for biodata in biodatas:
            self.add_biodata(biodata)

    def get_embedding(self, biodata_id: str, category: str = "overall") -> Optional[np.ndarray]:
        """Get embedding for a biodata category."""
        if biodata_id in self.embeddings:
            return self.embeddings[biodata_id].get(category)
        return None


class VectorMatchingEngine:
    """Semantic matching using vector embeddings and FAISS."""

    # Category weights for overall semantic score
    WEIGHTS = {
        "education": 15,
        "career": 15,
        "family": 10,
        "values": 20,
        "lifestyle": 15,
        "interests": 15,
        "expectations": 10,
    }

    def __init__(
        self,
        provider: str = "openai",
        embedding_model: Optional[str] = None
    ):
        """
        Initialize vector matching engine.

        Args:
            provider: Embedding provider ("openai" or "ollama")
            embedding_model: Model name for embeddings
        """
        self.generator = EmbeddingGenerator(provider=provider, model=embedding_model)
        self.biodata_embeddings = BiodataEmbeddings(self.generator)
        self.faiss_indices: dict[str, faiss.IndexFlatIP] = {}
        self.biodatas: dict[str, StructuredBiodata] = {}

    def index_biodatas(self, biodatas: list[StructuredBiodata], show_progress: bool = True):
        """
        Index biodatas for vector search.

        Args:
            biodatas: List of biodatas to index
            show_progress: Show progress indicator
        """
        print(f"Indexing {len(biodatas)} biodatas with embeddings...")

        # Store biodatas
        for biodata in biodatas:
            self.biodatas[biodata.id] = biodata

        # Generate embeddings
        self.biodata_embeddings.add_biodatas(biodatas, show_progress)

        # Build FAISS indices for each category
        categories = BiodataEmbeddings.CATEGORIES + ["overall"]

        for category in categories:
            # Collect embeddings for this category
            embeddings = []
            for biodata_id in self.biodata_embeddings.biodata_ids:
                emb = self.biodata_embeddings.get_embedding(biodata_id, category)
                if emb is not None:
                    embeddings.append(emb)

            if embeddings:
                # Stack into matrix and normalize for cosine similarity
                embedding_matrix = np.vstack(embeddings)
                faiss.normalize_L2(embedding_matrix)

                # Create index
                dim = embedding_matrix.shape[1]
                index = faiss.IndexFlatIP(dim)  # Inner product = cosine similarity after normalization
                index.add(embedding_matrix)
                self.faiss_indices[category] = index

        print(f"Indexed {len(biodatas)} biodatas across {len(categories)} categories")

    def _cosine_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """Calculate cosine similarity between two vectors."""
        if np.linalg.norm(vec1) == 0 or np.linalg.norm(vec2) == 0:
            return 0.0

        vec1_norm = vec1 / np.linalg.norm(vec1)
        vec2_norm = vec2 / np.linalg.norm(vec2)

        similarity = np.dot(vec1_norm, vec2_norm)
        # Convert from [-1, 1] to [0, 100]
        return float((similarity + 1) * 50)

    def compute_semantic_match(
        self,
        primary: StructuredBiodata,
        secondary: StructuredBiodata
    ) -> SemanticMatch:
        """
        Compute semantic similarity between two biodatas.

        Args:
            primary: Primary biodata
            secondary: Secondary biodata

        Returns:
            SemanticMatch with category-wise scores
        """
        # Ensure both biodatas are indexed
        if primary.id not in self.biodata_embeddings.embeddings:
            self.biodata_embeddings.add_biodata(primary)
        if secondary.id not in self.biodata_embeddings.embeddings:
            self.biodata_embeddings.add_biodata(secondary)

        # Calculate category-wise semantic similarity
        category_scores = {}
        for category in BiodataEmbeddings.CATEGORIES:
            emb1 = self.biodata_embeddings.get_embedding(primary.id, category)
            emb2 = self.biodata_embeddings.get_embedding(secondary.id, category)

            if emb1 is not None and emb2 is not None:
                category_scores[category] = self._cosine_similarity(emb1, emb2)
            else:
                category_scores[category] = 50.0  # Neutral score

        # Calculate weighted overall score
        overall_score = sum(
            category_scores[cat] * self.WEIGHTS[cat]
            for cat in self.WEIGHTS
        ) / 100

        return SemanticMatch(
            primary_id=primary.id,
            secondary_id=secondary.id,
            primary_name=primary.basic.name or "Unknown",
            secondary_name=secondary.basic.name or "Unknown",
            overall_semantic_score=overall_score,
            education_semantic=category_scores["education"],
            career_semantic=category_scores["career"],
            family_semantic=category_scores["family"],
            values_semantic=category_scores["values"],
            lifestyle_semantic=category_scores["lifestyle"],
            interests_semantic=category_scores["interests"],
            expectations_semantic=category_scores["expectations"],
        )

    def find_similar(
        self,
        biodata: StructuredBiodata,
        top_k: int = 10,
        category: str = "overall"
    ) -> list[tuple[str, float]]:
        """
        Find most similar biodatas using FAISS.

        Args:
            biodata: Query biodata
            top_k: Number of results to return
            category: Category to search ("overall" or specific category)

        Returns:
            List of (biodata_id, similarity_score) tuples
        """
        if category not in self.faiss_indices:
            return []

        # Ensure biodata is embedded
        if biodata.id not in self.biodata_embeddings.embeddings:
            self.biodata_embeddings.add_biodata(biodata)

        # Get query embedding
        query_emb = self.biodata_embeddings.get_embedding(biodata.id, category)
        if query_emb is None:
            return []

        # Normalize for cosine similarity
        query_emb = query_emb.reshape(1, -1).copy()
        faiss.normalize_L2(query_emb)

        # Search
        index = self.faiss_indices[category]
        k = min(top_k + 1, index.ntotal)  # +1 to account for self-match

        similarities, indices = index.search(query_emb, k)

        # Build results (excluding self)
        results = []
        for sim, idx in zip(similarities[0], indices[0]):
            if idx < len(self.biodata_embeddings.biodata_ids):
                match_id = self.biodata_embeddings.biodata_ids[idx]
                if match_id != biodata.id:
                    # Convert similarity to 0-100 scale
                    score = float((sim + 1) * 50)
                    results.append((match_id, score))

        return results[:top_k]


class HybridMatchingEngine:
    """Combines rule-based and vector-based matching for best results."""

    def __init__(
        self,
        provider: str = "openai",
        rule_weight: float = 0.5,
        semantic_weight: float = 0.5
    ):
        """
        Initialize hybrid matching engine.

        Args:
            provider: Provider for embeddings
            rule_weight: Weight for rule-based scores (0-1)
            semantic_weight: Weight for semantic scores (0-1)
        """
        from matching_engine import MatchingEngine

        self.rule_engine = MatchingEngine()
        self.vector_engine = VectorMatchingEngine(provider=provider)
        self.rule_weight = rule_weight
        self.semantic_weight = semantic_weight

    def _generate_compatibility_summary(
        self,
        primary: "StructuredBiodata",
        secondary: "StructuredBiodata",
        rule_match,
        semantic_match,
        hybrid_score: float
    ) -> dict:
        """
        Generate a textual compatibility summary explaining why profiles match or don't.

        Returns:
            dict with 'summary', 'strengths', and 'concerns' keys
        """
        strengths = []
        concerns = []

        # Get category scores
        cat_scores = rule_match.to_dict().get("category_scores", {})
        sem_scores = semantic_match.to_dict().get("category_semantic_scores", {})

        # Analyze each category
        category_analysis = {
            "values": ("Religious & Cultural values", primary.values, secondary.values),
            "education": ("Educational background", primary.education, secondary.education),
            "career": ("Career & Professional life", primary.career, secondary.career),
            "family": ("Family background", primary.family, secondary.family),
            "lifestyle": ("Lifestyle choices", primary.lifestyle, secondary.lifestyle),
            "interests": ("Hobbies & Interests", primary.interests, secondary.interests),
            "location": ("Location compatibility", primary.basic, secondary.basic),
        }

        for cat, (label, p_data, s_data) in category_analysis.items():
            score = cat_scores.get(cat, 50)
            sem_score = sem_scores.get(cat, 50)
            avg_score = (score + sem_score) / 2

            if avg_score >= 80:
                strengths.append(f"{label} - Excellent match!")
            elif avg_score >= 65:
                strengths.append(f"{label} - Good compatibility")
            elif avg_score < 40:
                concerns.append(f"{label} - May need discussion")

        # Add specific insights based on data
        p_basic = primary.basic
        s_basic = secondary.basic

        # Religion match
        if primary.values.religion and secondary.values.religion:
            if primary.values.religion.lower() == secondary.values.religion.lower():
                strengths.append(f"Same religion: {primary.values.religion}")
            else:
                concerns.append(f"Different religions: {primary.values.religion} vs {secondary.values.religion}")

        # Caste match
        if primary.values.caste and secondary.values.caste:
            if primary.values.caste.lower() == secondary.values.caste.lower():
                strengths.append(f"Same caste: {primary.values.caste}")

        # Location match
        if p_basic.location_city and s_basic.location_city:
            if p_basic.location_city.lower() == s_basic.location_city.lower():
                strengths.append(f"Same city: {p_basic.location_city}")
            elif p_basic.location_state and s_basic.location_state:
                if p_basic.location_state.lower() == s_basic.location_state.lower():
                    strengths.append(f"Same state: {p_basic.location_state}")

        # Diet compatibility
        if primary.lifestyle.diet and secondary.lifestyle.diet:
            p_diet = primary.lifestyle.diet.lower()
            s_diet = secondary.lifestyle.diet.lower()
            if p_diet == s_diet:
                strengths.append(f"Same dietary preference: {primary.lifestyle.diet}")
            elif "veg" in p_diet and "non" in s_diet:
                concerns.append("Different dietary preferences (Veg vs Non-veg)")

        # Education level
        if primary.education.highest_degree and secondary.education.highest_degree:
            strengths.append(f"Education: {secondary.education.highest_degree}")

        # Generate summary text
        if hybrid_score >= 85:
            rating = "Excellent Match"
            emoji = "🌟"
            summary_text = f"This is an excellent match! {secondary.basic.name or 'This profile'} shows very high compatibility across most categories."
        elif hybrid_score >= 70:
            rating = "Very Good Match"
            emoji = "💚"
            summary_text = f"A very promising match with good compatibility in key areas."
        elif hybrid_score >= 55:
            rating = "Good Match"
            emoji = "👍"
            summary_text = f"A decent match with some compatible aspects worth exploring."
        elif hybrid_score >= 40:
            rating = "Moderate Match"
            emoji = "🤔"
            summary_text = f"Some compatibility but several areas may need discussion."
        else:
            rating = "Low Compatibility"
            emoji = "⚠️"
            summary_text = f"Limited compatibility. May face challenges in key areas."

        return {
            "rating": rating,
            "emoji": emoji,
            "summary": summary_text,
            "strengths": strengths[:5],  # Top 5 strengths
            "concerns": concerns[:3],     # Top 3 concerns
        }

    def index_biodatas(self, biodatas: list[StructuredBiodata], show_progress: bool = True):
        """Index biodatas for vector matching."""
        self.vector_engine.index_biodatas(biodatas, show_progress)

    def match(
        self,
        primary: StructuredBiodata,
        secondary: StructuredBiodata
    ) -> dict:
        """
        Calculate hybrid match score combining rule-based and semantic matching.

        Args:
            primary: Primary biodata
            secondary: Secondary biodata

        Returns:
            Dictionary with combined match results
        """
        # Get rule-based match
        rule_match = self.rule_engine.match(primary, secondary)

        # If gender mismatch, return early
        if not rule_match.is_match:
            return {
                "primary_id": primary.id,
                "secondary_id": secondary.id,
                "primary_name": primary.basic.name or "Unknown",
                "secondary_name": secondary.basic.name or "Unknown",
                "is_match": False,
                "rejection_reason": rule_match.rejection_reason,
                "hybrid_score": 0,
                "rule_score": 0,
                "semantic_score": 0,
            }

        # Get semantic match
        semantic_match = self.vector_engine.compute_semantic_match(primary, secondary)

        # Calculate hybrid score
        hybrid_score = (
            rule_match.overall_score * self.rule_weight +
            semantic_match.overall_semantic_score * self.semantic_weight
        )

        # Generate compatibility summary
        compatibility = self._generate_compatibility_summary(
            primary, secondary, rule_match, semantic_match, hybrid_score
        )

        # Calculate Guna Milan (Kundli matching) if astro data available
        guna_milan = match_kundli(primary, secondary)

        return {
            "primary_id": primary.id,
            "secondary_id": secondary.id,
            "primary_name": primary.basic.name or "Unknown",
            "secondary_name": secondary.basic.name or "Unknown",
            "is_match": True,
            "hybrid_score": round(hybrid_score, 1),
            "rule_score": round(rule_match.overall_score, 1),
            "semantic_score": round(semantic_match.overall_semantic_score, 1),
            "rule_details": rule_match.to_dict(),
            "semantic_details": semantic_match.to_dict(),
            "compatibility": compatibility,
            "guna_milan": guna_milan,  # Will be None if astro data not available
        }

    def match_all(
        self,
        primary: StructuredBiodata,
        secondaries: list[StructuredBiodata]
    ) -> list[dict]:
        """
        Match primary against all secondaries with hybrid scoring.

        Returns:
            List of match results sorted by hybrid_score
        """
        results = []

        for secondary in secondaries:
            if secondary.id != primary.id:
                result = self.match(primary, secondary)
                results.append(result)

        # Sort by match status then hybrid score
        results.sort(key=lambda r: (r["is_match"], r.get("hybrid_score", 0)), reverse=True)

        return results


def load_biodatas(json_path: str) -> list[StructuredBiodata]:
    """Load biodatas from extracted JSON file."""
    with open(json_path) as f:
        data = json.load(f)
    return [StructuredBiodata(**profile) for profile in data["profiles"]]


def main():
    """CLI interface for vector-based matching."""
    import argparse

    parser = argparse.ArgumentParser(description="Semantic biodata matching with embeddings")
    parser.add_argument(
        "biodatas_json",
        help="Path to extracted biodatas JSON file"
    )
    parser.add_argument(
        "--primary",
        help="ID of primary biodata (default: first profile)"
    )
    parser.add_argument(
        "--provider",
        choices=["openai", "ollama", "gemini"],
        default="openai",
        help="Embedding provider (default: openai)"
    )
    parser.add_argument(
        "--output",
        default="./output/hybrid_matches.json",
        help="Output file for match results"
    )
    parser.add_argument(
        "--rule-weight",
        type=float,
        default=0.5,
        help="Weight for rule-based scoring (0-1, default: 0.5)"
    )
    parser.add_argument(
        "--semantic-weight",
        type=float,
        default=0.5,
        help="Weight for semantic scoring (0-1, default: 0.5)"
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

    # Initialize hybrid engine
    engine = HybridMatchingEngine(
        provider=args.provider,
        rule_weight=args.rule_weight,
        semantic_weight=args.semantic_weight
    )

    # Index all biodatas
    engine.index_biodatas(biodatas)

    # Get matches
    secondaries = [b for b in biodatas if b.id != primary.id]
    print(f"\nMatching against {len(secondaries)} profiles...")

    matches = engine.match_all(primary, secondaries)

    # Display results
    print("\n" + "=" * 70)
    print("HYBRID MATCH RESULTS (Rule-based + Semantic)")
    print("=" * 70)

    for match in matches:
        status = "MATCH" if match["is_match"] else "NO MATCH"
        print(f"\n{match['secondary_name']} ({match['secondary_id']})")
        print(f"  Status: {status}")

        if match.get("rejection_reason"):
            print(f"  Reason: {match['rejection_reason']}")
        else:
            print(f"  Hybrid Score:   {match['hybrid_score']:.1f}%")
            print(f"  Rule Score:     {match['rule_score']:.1f}%")
            print(f"  Semantic Score: {match['semantic_score']:.1f}%")

    # Save results
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    results = {
        "primary": {
            "id": primary.id,
            "name": primary.basic.name
        },
        "weights": {
            "rule": args.rule_weight,
            "semantic": args.semantic_weight
        },
        "matches": matches
    }

    with open(output_path, "w") as f:
        json.dump(results, f, indent=2)

    print(f"\nResults saved to {output_path}")


if __name__ == "__main__":
    main()
