"""
LLM-based biodata extraction using OpenAI, Anthropic, Gemini, or Ollama APIs.
Converts raw biodata text or images into structured JSON format.
Supports vision LLMs for image-based extraction.
"""
import json
import os
import base64
from typing import Optional
from openai import OpenAI
from anthropic import Anthropic

from schemas import StructuredBiodata


IMAGE_EXTRACTION_PROMPT = """You are an expert at extracting structured information from matrimonial biodata images.

Look at this biodata image carefully and extract ALL available information into a structured JSON format.

IMPORTANT GUIDELINES:
1. Read all text visible in the image carefully
2. Extract ONLY information that is explicitly visible or can be clearly inferred
3. Use null for fields where information is not visible
4. Create natural language summaries (text_summary) for each section
5. Be consistent with formatting (e.g., heights as 5'4", ages as numbers)
6. For lists (hobbies, interests), extract individual items

Return a valid JSON object with this structure:
{{
    "basic": {{
        "name": "string or null",
        "age": "number or null",
        "gender": "string or null",
        "height": "string or null",
        "weight": "string or null",
        "marital_status": "string or null",
        "location_city": "string or null",
        "location_state": "string or null",
        "location_country": "string, default India",
        "mother_tongue": "string or null",
        "text_summary": "Brief summary of basic info"
    }},
    "education": {{
        "highest_degree": "string or null",
        "field_of_study": "string or null",
        "institution": "string or null",
        "additional_qualifications": ["list of strings"],
        "text_summary": "Brief summary of education"
    }},
    "career": {{
        "profession": "string or null",
        "designation": "string or null",
        "company": "string or null",
        "company_type": "MNC/Startup/Government/Private/etc or null",
        "income_range": "string or null",
        "work_location": "string or null",
        "years_of_experience": "number or null",
        "text_summary": "Brief summary of career"
    }},
    "family": {{
        "family_type": "Nuclear/Joint or null",
        "father_occupation": "string or null",
        "mother_occupation": "string or null",
        "siblings": "string description or null",
        "family_status": "string or null",
        "family_values": "Traditional/Moderate/Liberal or null",
        "native_place": "string or null",
        "text_summary": "Brief summary of family"
    }},
    "values": {{
        "religion": "string or null",
        "caste": "string or null",
        "sub_caste": "string or null",
        "gothra": "string or null",
        "spiritual_outlook": "string or null",
        "religious_practices": "string or null",
        "text_summary": "Brief summary of values"
    }},
    "lifestyle": {{
        "diet": "Vegetarian/Non-Vegetarian/Eggetarian/Vegan or null",
        "drinking": "No/Occasionally/Yes or null",
        "smoking": "No/Occasionally/Yes or null",
        "fitness_habits": "string or null",
        "living_situation": "string or null",
        "text_summary": "Brief summary of lifestyle"
    }},
    "interests": {{
        "hobbies": ["list of hobbies"],
        "interests": ["list of interests"],
        "sports": ["list of sports"],
        "music_preferences": ["list of music preferences"],
        "travel_interests": "string or null",
        "text_summary": "Brief summary of interests"
    }},
    "expectations": {{
        "age_range": "string like '25-30' or null",
        "height_range": "string or null",
        "education_preference": "string or null",
        "profession_preference": "string or null",
        "location_preference": "string or null",
        "caste_preference": "string or null",
        "other_expectations": "string or null",
        "text_summary": "Brief summary of expectations"
    }},
    "astro": {{
        "rashi": "Moon sign in Hindi or English (e.g., Mesh/Aries, Vrishabh/Taurus, Mithun/Gemini, Kark/Cancer, Simha/Leo, Kanya/Virgo, Tula/Libra, Vrishchik/Scorpio, Dhanu/Sagittarius, Makar/Capricorn, Kumbh/Aquarius, Meen/Pisces) or null",
        "nakshatra": "Birth star (e.g., Ashwini, Bharani, Krittika, Rohini, Mrigashira, Ardra, Punarvasu, Pushya, Ashlesha, Magha, Purva Phalguni, Uttara Phalguni, Hasta, Chitra, Swati, Vishakha, Anuradha, Jyeshtha, Mula, Purva Ashadha, Uttara Ashadha, Shravana, Dhanishta, Shatabhisha, Purva Bhadrapada, Uttara Bhadrapada, Revati) or null",
        "nakshatra_pada": "Quarter 1-4 or null",
        "date_of_birth": "Date of birth in DD/MM/YYYY format (extract from DOB, Date of Birth, Birth Date, Janam Tithi, etc.) or null",
        "time_of_birth": "Time of birth in HH:MM AM/PM or 24-hour format (extract from TOB, Time of Birth, Birth Time, Janam Samay, etc.) or null",
        "place_of_birth": "Place/city of birth (extract from POB, Place of Birth, Birth Place, Janam Sthan, etc.) or null",
        "manglik": "Yes/No/Partial/Anshik or null",
        "text_summary": "Brief summary of astrological details including birth details if available"
    }},
    "extraction_confidence": "number between 0 and 1"
}}

IMPORTANT FOR ASTRO SECTION:
- Even if rashi/nakshatra are not mentioned, ALWAYS look for Date of Birth (DOB), Time of Birth (TOB), and Place of Birth (POB)
- These may appear in different sections of the biodata (Personal Info, Kundli section, etc.)
- Birth date may be written as "15/03/1995", "15-03-1995", "March 15, 1995", "15th March 1995", etc.
- Birth time may be written as "10:30 AM", "10:30 am", "10.30 AM", "Morning 10:30", etc.
- Birth place is usually a city name like "Mumbai", "Delhi", "Pune", etc.

Return ONLY the JSON object, no additional text or markdown formatting."""


EXTRACTION_PROMPT = """You are an expert at extracting structured information from matrimonial biodatas.

Given the following biodata text, extract all available information into a structured JSON format.

IMPORTANT GUIDELINES:
1. Extract ONLY information that is explicitly stated or can be clearly inferred
2. Use null for fields where information is not available
3. Create natural language summaries (text_summary) for each section that capture the essence
4. Be consistent with formatting (e.g., heights as 5'4", ages as numbers)
5. For lists (hobbies, interests), extract individual items
6. Identify implicit information (e.g., "works at TCS" implies IT profession)

OUTPUT FORMAT:
Return a valid JSON object with this structure:
{{
    "basic": {{
        "name": "string or null",
        "age": "number or null",
        "gender": "string or null",
        "height": "string or null",
        "weight": "string or null",
        "marital_status": "string or null",
        "location_city": "string or null",
        "location_state": "string or null",
        "location_country": "string, default India",
        "mother_tongue": "string or null",
        "text_summary": "Brief natural language summary of basic info"
    }},
    "education": {{
        "highest_degree": "string or null",
        "field_of_study": "string or null",
        "institution": "string or null",
        "additional_qualifications": ["list of strings"],
        "text_summary": "Brief summary of educational background"
    }},
    "career": {{
        "profession": "string or null",
        "designation": "string or null",
        "company": "string or null",
        "company_type": "MNC/Startup/Government/Private/etc or null",
        "income_range": "string or null",
        "work_location": "string or null",
        "years_of_experience": "number or null",
        "text_summary": "Brief summary of career"
    }},
    "family": {{
        "family_type": "Nuclear/Joint or null",
        "father_occupation": "string or null",
        "mother_occupation": "string or null",
        "siblings": "string description or null",
        "family_status": "string or null",
        "family_values": "Traditional/Moderate/Liberal or null",
        "native_place": "string or null",
        "text_summary": "Brief summary of family background"
    }},
    "values": {{
        "religion": "string or null",
        "caste": "string or null",
        "sub_caste": "string or null",
        "gothra": "string or null",
        "spiritual_outlook": "string or null",
        "religious_practices": "string or null",
        "text_summary": "Brief summary of values and beliefs"
    }},
    "lifestyle": {{
        "diet": "Vegetarian/Non-Vegetarian/Eggetarian/Vegan or null",
        "drinking": "No/Occasionally/Yes or null",
        "smoking": "No/Occasionally/Yes or null",
        "fitness_habits": "string or null",
        "living_situation": "string or null",
        "text_summary": "Brief summary of lifestyle"
    }},
    "interests": {{
        "hobbies": ["list of hobbies"],
        "interests": ["list of interests"],
        "sports": ["list of sports"],
        "music_preferences": ["list of music preferences"],
        "travel_interests": "string or null",
        "text_summary": "Brief summary of interests and hobbies"
    }},
    "expectations": {{
        "age_range": "string like '25-30' or null",
        "height_range": "string or null",
        "education_preference": "string or null",
        "profession_preference": "string or null",
        "location_preference": "string or null",
        "caste_preference": "string or null",
        "other_expectations": "string or null",
        "text_summary": "Brief summary of partner expectations"
    }},
    "astro": {{
        "rashi": "Moon sign in Hindi or English (e.g., Mesh/Aries, Vrishabh/Taurus, Mithun/Gemini, Kark/Cancer, Simha/Leo, Kanya/Virgo, Tula/Libra, Vrishchik/Scorpio, Dhanu/Sagittarius, Makar/Capricorn, Kumbh/Aquarius, Meen/Pisces) or null",
        "nakshatra": "Birth star (e.g., Ashwini, Bharani, Krittika, Rohini, Mrigashira, Ardra, Punarvasu, Pushya, Ashlesha, Magha, Purva Phalguni, Uttara Phalguni, Hasta, Chitra, Swati, Vishakha, Anuradha, Jyeshtha, Mula, Purva Ashadha, Uttara Ashadha, Shravana, Dhanishta, Shatabhisha, Purva Bhadrapada, Uttara Bhadrapada, Revati) or null",
        "nakshatra_pada": "Quarter 1-4 or null",
        "date_of_birth": "Date of birth in DD/MM/YYYY format (extract from DOB, Date of Birth, Birth Date, Janam Tithi, etc.) or null",
        "time_of_birth": "Time of birth in HH:MM AM/PM or 24-hour format (extract from TOB, Time of Birth, Birth Time, Janam Samay, etc.) or null",
        "place_of_birth": "Place/city of birth (extract from POB, Place of Birth, Birth Place, Janam Sthan, etc.) or null",
        "manglik": "Yes/No/Partial/Anshik or null",
        "text_summary": "Brief summary of astrological details including birth details if available"
    }},
    "extraction_confidence": "number between 0 and 1 indicating how complete the extraction is"
}}

IMPORTANT FOR ASTRO SECTION:
- Even if rashi/nakshatra are not mentioned, ALWAYS look for Date of Birth (DOB), Time of Birth (TOB), and Place of Birth (POB)
- These may appear in different sections of the biodata (Personal Info, Kundli section, etc.)
- Birth date may be written as "15/03/1995", "15-03-1995", "March 15, 1995", "15th March 1995", etc.
- Birth time may be written as "10:30 AM", "10:30 am", "10.30 AM", "Morning 10:30", etc.
- Birth place is usually a city name like "Mumbai", "Delhi", "Pune", etc.

BIODATA TEXT:
---
{biodata_text}
---

Return ONLY the JSON object, no additional text or markdown formatting."""


class LLMExtractor:
    """Extract structured biodata using LLM APIs."""

    def __init__(
        self,
        provider: str = "ollama",
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        ollama_base_url: Optional[str] = None
    ):
        """
        Initialize the LLM extractor.

        Args:
            provider: "ollama" (default, free local), "openai", "anthropic", or "gemini"
            model: Model name (defaults based on provider)
            api_key: API key (not needed for ollama)
            ollama_base_url: Ollama server URL (default: http://localhost:11434/v1)
        """
        self.provider = provider.lower()

        if self.provider == "ollama":
            # Ollama uses OpenAI-compatible API
            self.model = model or "codellama"
            base_url = ollama_base_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")
            self.client = OpenAI(base_url=base_url, api_key="ollama")  # api_key required but not used
        elif self.provider == "openai":
            self.model = model or "gpt-4o"
            base_url = os.getenv("OPENAI_BASE_URL")
            import httpx
            # Always use SSL verify=False for corporate proxy compatibility
            self.client = OpenAI(
                api_key=api_key or os.getenv("OPENAI_API_KEY"),
                base_url=base_url,
                http_client=httpx.Client(verify=False)
            )
        elif self.provider == "anthropic":
            self.model = model or "claude-3-haiku-20240307"
            self.client = Anthropic(api_key=api_key or os.getenv("ANTHROPIC_API_KEY"))
        elif self.provider == "gemini":
            from google import genai
            from google.genai import types
            import httpx
            self.model = model or "gemini-2.0-flash"
            # Create httpx client (SSL verify=False for corporate proxy compatibility)
            http_client = httpx.Client(verify=False)
            http_options = types.HttpOptions(httpx_client=http_client)
            self.genai_client = genai.Client(
                api_key=api_key or os.getenv("GOOGLE_API_KEY"),
                http_options=http_options
            )
        else:
            raise ValueError(f"Unsupported provider: {provider}. Use 'ollama', 'openai', 'anthropic', or 'gemini'")

    def extract(
        self,
        biodata_text: str,
        biodata_id: str,
        source_file: Optional[str] = None
    ) -> StructuredBiodata:
        """
        Extract structured data from biodata text.

        Args:
            biodata_text: Raw biodata text
            biodata_id: Unique identifier for this biodata
            source_file: Original filename

        Returns:
            StructuredBiodata object
        """
        prompt = EXTRACTION_PROMPT.format(biodata_text=biodata_text)

        if self.provider in ("openai", "ollama"):
            response = self._extract_openai(prompt)
        elif self.provider == "gemini":
            response = self._extract_gemini(prompt)
        else:
            response = self._extract_anthropic(prompt)

        # Parse JSON response
        try:
            # Clean up response if needed
            response = response.strip()
            if response.startswith("```json"):
                response = response[7:]
            if response.startswith("```"):
                response = response[3:]
            if response.endswith("```"):
                response = response[:-3]

            # Fix common JSON issues from LLMs
            import re
            response = response.strip()
            # Remove trailing commas before } or ]
            response = re.sub(r',(\s*[}\]])', r'\1', response)

            data = json.loads(response)
        except json.JSONDecodeError as e:
            raise ValueError(f"Failed to parse LLM response as JSON: {e}\nResponse: {response[:500]}")

        # Convert None to empty lists for list fields in interests
        if "interests" in data and data["interests"]:
            for field in ["hobbies", "interests", "sports", "music_preferences"]:
                if data["interests"].get(field) is None:
                    data["interests"][field] = []

        # Convert None to empty lists for additional_qualifications in education
        if "education" in data and data["education"]:
            if data["education"].get("additional_qualifications") is None:
                data["education"]["additional_qualifications"] = []

        # Ensure all text_summary fields are strings (not None)
        # LLMs sometimes return null for these required fields
        sections_with_summary = ["basic", "education", "career", "family",
                                  "values", "lifestyle", "interests", "expectations", "astro"]
        for section in sections_with_summary:
            if section in data and data[section]:
                if data[section].get("text_summary") is None:
                    data[section]["text_summary"] = ""

        # Handle astro data - ensure it has proper defaults
        astro_data = data.get("astro")
        if astro_data:
            if astro_data.get("text_summary") is None:
                astro_data["text_summary"] = ""

        # Build structured biodata
        return StructuredBiodata(
            id=biodata_id,
            source_file=source_file,
            basic=data.get("basic", {}),
            education=data.get("education", {}),
            career=data.get("career", {}),
            family=data.get("family", {}),
            values=data.get("values", {}),
            lifestyle=data.get("lifestyle", {}),
            interests=data.get("interests", {}),
            expectations=data.get("expectations", {}),
            astro=astro_data,
            raw_text=biodata_text,
            extraction_confidence=data.get("extraction_confidence", 0.5)
        )

    def _extract_openai(self, prompt: str, image_data: Optional[tuple] = None) -> str:
        """
        Call OpenAI API for extraction.

        Args:
            prompt: The extraction prompt
            image_data: Optional tuple of (base64_data, mime_type) for vision extraction
        """
        if image_data:
            base64_data, mime_type = image_data
            messages = [
                {
                    "role": "system",
                    "content": "You are a precise data extraction assistant. Extract all biodata information from the image and return valid JSON."
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{mime_type};base64,{base64_data}"
                            }
                        },
                        {
                            "type": "text",
                            "text": prompt
                        }
                    ]
                }
            ]
        else:
            messages = [
                {
                    "role": "system",
                    "content": "You are a precise data extraction assistant. Always return valid JSON."
                },
                {"role": "user", "content": prompt}
            ]

        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.1,  # Low temperature for consistent extraction
            max_tokens=2000
        )
        return response.choices[0].message.content

    def _extract_anthropic(self, prompt: str, image_data: Optional[tuple] = None) -> str:
        """
        Call Anthropic API for extraction.

        Args:
            prompt: The extraction prompt
            image_data: Optional tuple of (base64_data, mime_type) for vision extraction
        """
        if image_data:
            base64_data, mime_type = image_data
            messages = [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": mime_type,
                                "data": base64_data
                            }
                        },
                        {
                            "type": "text",
                            "text": prompt
                        }
                    ]
                }
            ]
        else:
            messages = [
                {"role": "user", "content": prompt}
            ]

        response = self.client.messages.create(
            model=self.model,
            max_tokens=2000,
            messages=messages
        )
        return response.content[0].text

    def _extract_gemini(self, prompt: str, image_data: Optional[tuple] = None) -> str:
        """
        Call Google Gemini API for extraction.

        Args:
            prompt: The extraction prompt
            image_data: Optional tuple of (base64_data, mime_type) for vision extraction
        """
        from google.genai import types

        if image_data:
            base64_data, mime_type = image_data

            # Create image part for the new API
            image_part = types.Part.from_bytes(
                data=base64.b64decode(base64_data),
                mime_type=mime_type
            )

            # Generate with image
            response = self.genai_client.models.generate_content(
                model=self.model,
                contents=[image_part, prompt]
            )
        else:
            response = self.genai_client.models.generate_content(
                model=self.model,
                contents=prompt
            )

        return response.text

    def extract_from_image(
        self,
        image_path: str,
        biodata_id: str,
        source_file: Optional[str] = None
    ) -> StructuredBiodata:
        """
        Extract structured data from a biodata image using vision LLM.

        Args:
            image_path: Path to the image file
            biodata_id: Unique identifier for this biodata
            source_file: Original filename

        Returns:
            StructuredBiodata object
        """
        from file_extractor import load_image_as_base64

        # Load image as base64
        base64_data, mime_type = load_image_as_base64(image_path)
        image_data = (base64_data, mime_type)

        # Use vision-capable model
        vision_model = self._get_vision_model()

        # Create extraction prompt for image
        prompt = IMAGE_EXTRACTION_PROMPT

        # Call appropriate API with image
        original_model = self.model
        self.model = vision_model

        try:
            if self.provider in ("openai", "ollama"):
                response = self._extract_openai(prompt, image_data)
            elif self.provider == "gemini":
                response = self._extract_gemini(prompt, image_data)
            else:
                response = self._extract_anthropic(prompt, image_data)
        finally:
            self.model = original_model

        # Parse JSON response (same as text extraction)
        try:
            import re
            response = response.strip()
            if response.startswith("```json"):
                response = response[7:]
            if response.startswith("```"):
                response = response[3:]
            if response.endswith("```"):
                response = response[:-3]

            # Fix common JSON issues from LLMs
            response = response.strip()
            response = re.sub(r',(\s*[}\]])', r'\1', response)

            data = json.loads(response)
        except json.JSONDecodeError as e:
            raise ValueError(f"Failed to parse LLM response as JSON: {e}\nResponse: {response[:500]}")

        # Convert None to empty lists for list fields
        if "interests" in data and data["interests"]:
            for field in ["hobbies", "interests", "sports", "music_preferences"]:
                if data["interests"].get(field) is None:
                    data["interests"][field] = []

        if "education" in data and data["education"]:
            if data["education"].get("additional_qualifications") is None:
                data["education"]["additional_qualifications"] = []

        # Ensure all text_summary fields are strings (not None)
        sections_with_summary = ["basic", "education", "career", "family",
                                  "values", "lifestyle", "interests", "expectations", "astro"]
        for section in sections_with_summary:
            if section in data and data[section]:
                if data[section].get("text_summary") is None:
                    data[section]["text_summary"] = ""

        # Handle astro data
        astro_data = data.get("astro")
        if astro_data and astro_data.get("text_summary") is None:
            astro_data["text_summary"] = ""

        # Build structured biodata
        return StructuredBiodata(
            id=biodata_id,
            source_file=source_file or image_path,
            basic=data.get("basic", {}),
            education=data.get("education", {}),
            career=data.get("career", {}),
            family=data.get("family", {}),
            values=data.get("values", {}),
            lifestyle=data.get("lifestyle", {}),
            interests=data.get("interests", {}),
            expectations=data.get("expectations", {}),
            astro=astro_data,
            raw_text=f"[Extracted from image: {image_path}]",
            extraction_confidence=data.get("extraction_confidence", 0.5)
        )

    def extract_from_scanned_pdf(
        self,
        pdf_path: str,
        biodata_id: str,
        source_file: Optional[str] = None
    ) -> StructuredBiodata:
        """
        Extract structured data from a scanned PDF using vision LLM.

        Args:
            pdf_path: Path to the scanned PDF file
            biodata_id: Unique identifier for this biodata
            source_file: Original filename

        Returns:
            StructuredBiodata object
        """
        from file_extractor import extract_pdf_as_images

        # Convert PDF pages to images
        page_images = extract_pdf_as_images(pdf_path)

        if not page_images:
            raise ValueError(f"No pages found in PDF: {pdf_path}")

        # For now, use the first page (most biodatas are single page)
        # TODO: Support multi-page PDFs by combining results
        image_data = page_images[0]

        # Use vision-capable model
        vision_model = self._get_vision_model()

        # Create extraction prompt for image
        prompt = IMAGE_EXTRACTION_PROMPT

        # Call appropriate API with image
        original_model = self.model
        self.model = vision_model

        try:
            if self.provider in ("openai", "ollama"):
                response = self._extract_openai(prompt, image_data)
            elif self.provider == "gemini":
                response = self._extract_gemini(prompt, image_data)
            else:
                response = self._extract_anthropic(prompt, image_data)
        finally:
            self.model = original_model

        # Parse JSON response
        try:
            import re
            response = response.strip()
            if response.startswith("```json"):
                response = response[7:]
            if response.startswith("```"):
                response = response[3:]
            if response.endswith("```"):
                response = response[:-3]

            # Fix common JSON issues from LLMs
            response = response.strip()
            response = re.sub(r',(\s*[}\]])', r'\1', response)

            data = json.loads(response)
        except json.JSONDecodeError as e:
            raise ValueError(f"Failed to parse LLM response as JSON: {e}\nResponse: {response[:500]}")

        # Convert None to empty lists for list fields
        if "interests" in data and data["interests"]:
            for field in ["hobbies", "interests", "sports", "music_preferences"]:
                if data["interests"].get(field) is None:
                    data["interests"][field] = []

        if "education" in data and data["education"]:
            if data["education"].get("additional_qualifications") is None:
                data["education"]["additional_qualifications"] = []

        # Ensure all text_summary fields are strings (not None)
        sections_with_summary = ["basic", "education", "career", "family",
                                  "values", "lifestyle", "interests", "expectations", "astro"]
        for section in sections_with_summary:
            if section in data and data[section]:
                if data[section].get("text_summary") is None:
                    data[section]["text_summary"] = ""

        # Handle astro data
        astro_data = data.get("astro")
        if astro_data and astro_data.get("text_summary") is None:
            astro_data["text_summary"] = ""

        # Build structured biodata
        return StructuredBiodata(
            id=biodata_id,
            source_file=source_file or pdf_path,
            basic=data.get("basic", {}),
            education=data.get("education", {}),
            career=data.get("career", {}),
            family=data.get("family", {}),
            values=data.get("values", {}),
            lifestyle=data.get("lifestyle", {}),
            interests=data.get("interests", {}),
            expectations=data.get("expectations", {}),
            astro=astro_data,
            raw_text=f"[Extracted from scanned PDF: {pdf_path}]",
            extraction_confidence=data.get("extraction_confidence", 0.5)
        )

    def _get_vision_model(self) -> str:
        """Get the appropriate vision-capable model for the provider."""
        if self.provider == "openai":
            return "gpt-4o"  # GPT-4o has vision capabilities
        elif self.provider == "anthropic":
            return "claude-sonnet-4-20250514"  # Claude with vision
        elif self.provider == "ollama":
            return "llava"  # LLaVA for local vision (user needs to pull it)
        elif self.provider == "gemini":
            return "gemini-2.0-flash"  # Gemini has native vision support
        return self.model


# Standalone function for simple usage
def extract_biodata(
    text: str,
    biodata_id: str,
    provider: str = "ollama",
    source_file: Optional[str] = None
) -> StructuredBiodata:
    """
    Convenience function to extract biodata.

    Args:
        text: Raw biodata text
        biodata_id: Unique identifier
        provider: "ollama" (default, free local), "openai", or "anthropic"
        source_file: Original filename

    Returns:
        StructuredBiodata object
    """
    extractor = LLMExtractor(provider=provider)
    return extractor.extract(text, biodata_id, source_file)


if __name__ == "__main__":
    # Test with sample biodata
    sample = """
    MARRIAGE BIODATA

    Personal Information:
    Name: Anjali Mehta
    Age: 26 years
    Height: 5'5"
    Date of Birth: 15th March 1998
    Time of Birth: 10:30 AM
    Place of Birth: Ahmedabad
    Complexion: Fair
    Marital Status: Never Married

    Education:
    - B.Tech in Computer Science from NIT Trichy (2019)
    - MBA from ISB Hyderabad (2023)

    Career:
    Working as Senior Product Manager at Microsoft, Bangalore
    Annual Income: 35 LPA

    Family:
    Father: Retired Bank Manager
    Mother: Homemaker
    Brother: Software Engineer at Amazon
    Family Type: Nuclear
    Native: Ahmedabad, Gujarat

    Religion & Caste:
    Hindu, Brahmin (Gujarati)
    Gothra: Kashyap

    Lifestyle:
    - Pure Vegetarian
    - Non-smoker, Non-drinker
    - Practices yoga daily

    Hobbies:
    Reading, Classical dance (Bharatanatyam), Travel, Photography

    Partner Expectations:
    - Age: 27-32 years
    - Height: 5'8" and above
    - Education: Post Graduate (IIT/IIM preferred)
    - Profession: Well-settled professional
    - Location: Bangalore/Mumbai/Hyderabad
    - Caste: Brahmin preferred but open to other castes
    """

    print("Testing LLM extraction...")
    print("Note: Set OPENAI_API_KEY or ANTHROPIC_API_KEY environment variable")

    # Uncomment to test:
    # result = extract_biodata(sample, "test_001", provider="openai")
    # print(result.model_dump_json(indent=2))
