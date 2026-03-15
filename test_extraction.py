#!/usr/bin/env python3
"""
Quick test script for biodata extraction.
Run this to test the extraction pipeline.
"""
import os
import sys
import json

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from extraction_service import BiodataExtractionService


def test_single_extraction():
    """Test extraction from a single biodata file."""
    print("=" * 60)
    print("BIODATA EXTRACTION TEST")
    print("=" * 60)

    # Check for API key
    if not os.getenv("OPENAI_API_KEY") and not os.getenv("ANTHROPIC_API_KEY"):
        print("\n⚠️  No API key found!")
        print("Please set one of these environment variables:")
        print("  export OPENAI_API_KEY='your-key-here'")
        print("  export ANTHROPIC_API_KEY='your-key-here'")
        return

    # Determine provider
    provider = "openai" if os.getenv("OPENAI_API_KEY") else "anthropic"
    print(f"\nUsing provider: {provider}")

    # Initialize service
    service = BiodataExtractionService(
        provider=provider,
        output_dir="./output"
    )

    # Test with sample file
    sample_file = "./data/sample_biodatas/sample_01.txt"

    print(f"\nExtracting from: {sample_file}")
    print("-" * 60)

    try:
        result = service.extract_single(sample_file, biodata_id="test_profile_001")

        # Display results
        print("\n✅ EXTRACTION SUCCESSFUL!")
        print(f"\nConfidence Score: {result.extraction_confidence:.0%}")

        print("\n📋 BASIC INFO:")
        print(f"  Name: {result.basic.name}")
        print(f"  Age: {result.basic.age}")
        print(f"  Height: {result.basic.height}")
        print(f"  Location: {result.basic.location_city}, {result.basic.location_state}")
        print(f"  Summary: {result.basic.text_summary}")

        print("\n🎓 EDUCATION:")
        print(f"  Degree: {result.education.highest_degree}")
        print(f"  Field: {result.education.field_of_study}")
        print(f"  Institution: {result.education.institution}")
        print(f"  Summary: {result.education.text_summary}")

        print("\n💼 CAREER:")
        print(f"  Profession: {result.career.profession}")
        print(f"  Company: {result.career.company}")
        print(f"  Income: {result.career.income_range}")
        print(f"  Summary: {result.career.text_summary}")

        print("\n👨‍👩‍👧 FAMILY:")
        print(f"  Type: {result.family.family_type}")
        print(f"  Values: {result.family.family_values}")
        print(f"  Summary: {result.family.text_summary}")

        print("\n🙏 VALUES & BELIEFS:")
        print(f"  Religion: {result.values.religion}")
        print(f"  Caste: {result.values.caste}")
        print(f"  Summary: {result.values.text_summary}")

        print("\n🏃 LIFESTYLE:")
        print(f"  Diet: {result.lifestyle.diet}")
        print(f"  Drinking: {result.lifestyle.drinking}")
        print(f"  Smoking: {result.lifestyle.smoking}")
        print(f"  Summary: {result.lifestyle.text_summary}")

        print("\n🎨 INTERESTS:")
        print(f"  Hobbies: {', '.join(result.interests.hobbies[:5])}")
        print(f"  Summary: {result.interests.text_summary}")

        print("\n💑 PARTNER EXPECTATIONS:")
        print(f"  Age Range: {result.expectations.age_range}")
        print(f"  Education: {result.expectations.education_preference}")
        print(f"  Summary: {result.expectations.text_summary}")

        # Save to file
        output_file = "./output/test_extraction.json"
        os.makedirs("./output", exist_ok=True)
        with open(output_file, 'w') as f:
            json.dump(result.model_dump(), f, indent=2)

        print(f"\n💾 Full result saved to: {output_file}")

    except Exception as e:
        print(f"\n❌ Extraction failed: {e}")
        raise


def test_batch_extraction():
    """Test extraction from multiple biodata files."""
    print("\n" + "=" * 60)
    print("BATCH EXTRACTION TEST")
    print("=" * 60)

    provider = "openai" if os.getenv("OPENAI_API_KEY") else "anthropic"

    service = BiodataExtractionService(
        provider=provider,
        output_dir="./output"
    )

    # Process all sample files
    results = service.extract_directory(
        "./data/sample_biodatas",
        extensions=[".txt"],
        show_progress=True
    )

    if results:
        # Save all results
        service.save_results(results, "batch_extraction.json")
        service.save_individual_results(results)

        print(f"\n✅ Successfully extracted {len(results)} biodatas!")

        # Summary
        print("\n📊 EXTRACTION SUMMARY:")
        for r in results:
            print(f"  - {r.id}: {r.basic.name} ({r.basic.age}y, {r.career.profession}) - {r.extraction_confidence:.0%} confidence")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--batch", action="store_true", help="Run batch extraction test")
    args = parser.parse_args()

    if args.batch:
        test_batch_extraction()
    else:
        test_single_extraction()
