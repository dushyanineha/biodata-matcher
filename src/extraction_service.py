"""
Main extraction service for batch processing biodatas.
Handles multiple files and provides progress tracking.
"""
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()
import json
import asyncio
from pathlib import Path
from typing import Optional
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
from tqdm import tqdm

from file_extractor import (
    extract_text_from_file,
    clean_extracted_text,
    is_image_file,
    is_scanned_pdf,
    extract_pdf_as_images,
    IMAGE_EXTENSIONS
)
from llm_extractor import LLMExtractor
from schemas import StructuredBiodata


class BiodataExtractionService:
    """Service for extracting structured data from multiple biodata files."""

    def __init__(
        self,
        provider: str = "ollama",
        model: Optional[str] = None,
        max_workers: int = 5,
        output_dir: str = "./output"
    ):
        """
        Initialize the extraction service.

        Args:
            provider: LLM provider ("ollama", "openai", "anthropic", or "gemini")
            model: Model name (uses default if not specified)
            max_workers: Maximum concurrent extractions
            output_dir: Directory to save extracted data
        """
        self.extractor = LLMExtractor(provider=provider, model=model)
        self.max_workers = max_workers
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def extract_single(
        self,
        file_path: str,
        biodata_id: Optional[str] = None
    ) -> StructuredBiodata:
        """
        Extract structured data from a single biodata file.
        Supports text files (PDF, DOCX, TXT) and images (JPG, PNG, etc.)

        Args:
            file_path: Path to the biodata file
            biodata_id: Custom ID (uses filename if not provided)

        Returns:
            StructuredBiodata object
        """
        path = Path(file_path)

        # Generate ID from filename if not provided
        if biodata_id is None:
            biodata_id = path.stem

        # Check if it's an image file
        if is_image_file(file_path):
            # Use vision LLM for image extraction
            result = self.extractor.extract_from_image(
                image_path=file_path,
                biodata_id=biodata_id,
                source_file=path.name
            )
        elif path.suffix.lower() == '.pdf' and is_scanned_pdf(file_path):
            # Scanned PDF - use vision LLM
            print(f"Detected scanned PDF, using Vision LLM...")
            result = self.extractor.extract_from_scanned_pdf(
                pdf_path=file_path,
                biodata_id=biodata_id,
                source_file=path.name
            )
        else:
            # Extract text from file
            raw_text = extract_text_from_file(file_path)
            cleaned_text = clean_extracted_text(raw_text)

            if not cleaned_text:
                raise ValueError(f"No text content found in {file_path}")

            # Extract structured data using LLM
            result = self.extractor.extract(
                biodata_text=cleaned_text,
                biodata_id=biodata_id,
                source_file=path.name
            )

        return result

    def extract_from_text(
        self,
        text: str,
        biodata_id: str
    ) -> StructuredBiodata:
        """
        Extract structured data from raw text.

        Args:
            text: Raw biodata text
            biodata_id: Unique identifier

        Returns:
            StructuredBiodata object
        """
        cleaned_text = clean_extracted_text(text)
        return self.extractor.extract(cleaned_text, biodata_id)

    def extract_batch(
        self,
        file_paths: list[str],
        show_progress: bool = True
    ) -> list[StructuredBiodata]:
        """
        Extract structured data from multiple files.

        Args:
            file_paths: List of file paths to process
            show_progress: Show progress bar

        Returns:
            List of StructuredBiodata objects
        """
        results = []
        errors = []

        iterator = tqdm(file_paths, desc="Extracting biodatas") if show_progress else file_paths

        for i, file_path in enumerate(iterator):
            try:
                biodata_id = f"profile_{i+1:04d}"
                result = self.extract_single(file_path, biodata_id)
                results.append(result)
            except Exception as e:
                errors.append({"file": file_path, "error": str(e)})
                if show_progress:
                    tqdm.write(f"Error processing {file_path}: {e}")

        if errors:
            print(f"\nCompleted with {len(errors)} errors:")
            for err in errors[:5]:  # Show first 5 errors
                print(f"  - {err['file']}: {err['error']}")

        return results

    def extract_directory(
        self,
        directory: str,
        extensions: list[str] = [".pdf", ".docx", ".txt"] + IMAGE_EXTENSIONS,
        show_progress: bool = True
    ) -> list[StructuredBiodata]:
        """
        Extract all biodatas from a directory.
        Supports text files and images.

        Args:
            directory: Path to directory containing biodata files
            extensions: File extensions to process (includes images by default)
            show_progress: Show progress bar

        Returns:
            List of StructuredBiodata objects
        """
        dir_path = Path(directory)

        if not dir_path.exists():
            raise FileNotFoundError(f"Directory not found: {directory}")

        # Find all matching files
        files = []
        for ext in extensions:
            files.extend(dir_path.glob(f"*{ext}"))
            files.extend(dir_path.glob(f"*{ext.upper()}"))

        if not files:
            print(f"No files found with extensions {extensions} in {directory}")
            return []

        print(f"Found {len(files)} files to process")

        return self.extract_batch([str(f) for f in files], show_progress)

    def save_results(
        self,
        results: list[StructuredBiodata],
        filename: str = "extracted_biodatas.json"
    ) -> str:
        """
        Save extraction results to JSON file.

        Args:
            results: List of StructuredBiodata objects
            filename: Output filename

        Returns:
            Path to saved file
        """
        output_path = self.output_dir / filename

        data = {
            "extraction_timestamp": datetime.now().isoformat(),
            "total_profiles": len(results),
            "profiles": [r.model_dump() for r in results]
        }

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        print(f"Results saved to {output_path}")
        return str(output_path)

    def save_individual_results(
        self,
        results: list[StructuredBiodata],
        subfolder: str = "profiles"
    ) -> str:
        """
        Save each biodata to an individual JSON file.

        Args:
            results: List of StructuredBiodata objects
            subfolder: Subfolder name for individual files

        Returns:
            Path to output directory
        """
        output_subdir = self.output_dir / subfolder
        output_subdir.mkdir(parents=True, exist_ok=True)

        for result in results:
            file_path = output_subdir / f"{result.id}.json"
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(result.model_dump(), f, indent=2, ensure_ascii=False)

        print(f"Individual profiles saved to {output_subdir}")
        return str(output_subdir)


def main():
    """CLI interface for biodata extraction."""
    import argparse

    parser = argparse.ArgumentParser(description="Extract structured data from biodatas")
    parser.add_argument(
        "input",
        help="Input file or directory path"
    )
    parser.add_argument(
        "--provider",
        choices=["ollama", "openai", "anthropic", "gemini"],
        default="ollama",
        help="LLM provider (default: ollama)"
    )
    parser.add_argument(
        "--model",
        help="Model name (uses provider default if not specified)"
    )
    parser.add_argument(
        "--output",
        default="./output",
        help="Output directory (default: ./output)"
    )
    parser.add_argument(
        "--individual",
        action="store_true",
        help="Save each biodata as individual JSON file"
    )

    args = parser.parse_args()

    # Initialize service
    service = BiodataExtractionService(
        provider=args.provider,
        model=args.model,
        output_dir=args.output
    )

    input_path = Path(args.input)

    if input_path.is_dir():
        # Process directory
        results = service.extract_directory(str(input_path))
    else:
        # Process single file
        results = [service.extract_single(str(input_path))]

    if results:
        # Save results
        service.save_results(results)

        if args.individual:
            service.save_individual_results(results)

        print(f"\nSuccessfully extracted {len(results)} biodata(s)")


if __name__ == "__main__":
    main()
