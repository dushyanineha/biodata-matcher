"""
File extraction utilities for PDF, DOCX, text files, and images.
Extracts raw text from various biodata file formats.
Supports vision LLM for image-based extraction.
"""
import os
import base64
from pathlib import Path
from typing import Optional, Tuple
import fitz  # PyMuPDF


# Supported image extensions
IMAGE_EXTENSIONS = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp']


def extract_from_pdf(file_path: str) -> str:
    """
    Extract text from a PDF file.

    Args:
        file_path: Path to the PDF file

    Returns:
        Extracted text content
    """
    text_parts = []

    try:
        doc = fitz.open(file_path)

        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text()
            if text.strip():
                text_parts.append(text)

        doc.close()

    except Exception as e:
        raise ValueError(f"Failed to extract text from PDF: {e}")

    return "\n".join(text_parts)


def is_scanned_pdf(file_path: str) -> bool:
    """
    Check if a PDF is scanned (contains images but no text).

    Args:
        file_path: Path to the PDF file

    Returns:
        True if PDF appears to be scanned/image-based
    """
    try:
        doc = fitz.open(file_path)
        total_text = ""
        total_images = 0

        for page in doc:
            total_text += page.get_text()
            total_images += len(page.get_images())

        doc.close()

        # If there's very little text but images exist, it's likely scanned
        return len(total_text.strip()) < 50 and total_images > 0

    except Exception:
        return False


def extract_pdf_as_images(file_path: str) -> list[Tuple[str, str]]:
    """
    Convert PDF pages to base64 images for vision LLM processing.

    Args:
        file_path: Path to the PDF file

    Returns:
        List of (base64_data, mime_type) tuples for each page
    """
    images = []

    try:
        doc = fitz.open(file_path)

        for page_num in range(len(doc)):
            page = doc[page_num]
            # Render page to image at 2x resolution for better OCR
            mat = fitz.Matrix(2, 2)
            pix = page.get_pixmap(matrix=mat)

            # Convert to PNG bytes
            png_bytes = pix.tobytes("png")
            base64_data = base64.b64encode(png_bytes).decode('utf-8')
            images.append((base64_data, "image/png"))

        doc.close()

    except Exception as e:
        raise ValueError(f"Failed to convert PDF to images: {e}")

    return images


def extract_from_docx(file_path: str) -> str:
    """
    Extract text from a DOCX file.

    Args:
        file_path: Path to the DOCX file

    Returns:
        Extracted text content
    """
    try:
        from docx import Document

        doc = Document(file_path)
        text_parts = []

        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                text_parts.append(paragraph.text)

        # Also extract from tables
        for table in doc.tables:
            for row in table.rows:
                row_text = []
                for cell in row.cells:
                    if cell.text.strip():
                        row_text.append(cell.text.strip())
                if row_text:
                    text_parts.append(" | ".join(row_text))

        return "\n".join(text_parts)

    except Exception as e:
        raise ValueError(f"Failed to extract text from DOCX: {e}")


def extract_from_text(file_path: str) -> str:
    """
    Read text from a plain text file.

    Args:
        file_path: Path to the text file

    Returns:
        File content
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    except UnicodeDecodeError:
        # Try with different encoding
        with open(file_path, 'r', encoding='latin-1') as f:
            return f.read()


def is_image_file(file_path: str) -> bool:
    """Check if file is an image."""
    return Path(file_path).suffix.lower() in IMAGE_EXTENSIONS


def load_image_as_base64(file_path: str) -> Tuple[str, str]:
    """
    Load an image file and convert to base64.

    Args:
        file_path: Path to the image file

    Returns:
        Tuple of (base64_data, mime_type)
    """
    path = Path(file_path)
    extension = path.suffix.lower()

    mime_types = {
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
        '.png': 'image/png',
        '.gif': 'image/gif',
        '.bmp': 'image/bmp',
        '.webp': 'image/webp'
    }

    mime_type = mime_types.get(extension, 'image/jpeg')

    with open(file_path, 'rb') as f:
        image_data = base64.b64encode(f.read()).decode('utf-8')

    return image_data, mime_type


def extract_text_from_file(file_path: str) -> str:
    """
    Extract text from any supported file format.

    Supported formats: PDF, DOCX, TXT, MD
    Note: For images, use extract_from_image() with a vision LLM

    Args:
        file_path: Path to the file

    Returns:
        Extracted text content

    Raises:
        ValueError: If file format is not supported or is an image
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    extension = path.suffix.lower()

    if extension == '.pdf':
        return extract_from_pdf(file_path)
    elif extension == '.docx':
        return extract_from_docx(file_path)
    elif extension in ['.txt', '.md', '.text']:
        return extract_from_text(file_path)
    elif extension in IMAGE_EXTENSIONS:
        raise ValueError(f"Image files require vision LLM extraction. Use extract_from_image() instead.")
    else:
        raise ValueError(f"Unsupported file format: {extension}")


def extract_text_from_bytes(content: bytes, filename: str) -> str:
    """
    Extract text from file bytes (useful for uploaded files).

    Args:
        content: File content as bytes
        filename: Original filename (used to determine format)

    Returns:
        Extracted text content
    """
    import tempfile

    extension = Path(filename).suffix.lower()

    with tempfile.NamedTemporaryFile(suffix=extension, delete=False) as tmp:
        tmp.write(content)
        tmp_path = tmp.name

    try:
        text = extract_text_from_file(tmp_path)
    finally:
        os.unlink(tmp_path)

    return text


def clean_extracted_text(text: str) -> str:
    """
    Clean and normalize extracted text.

    Args:
        text: Raw extracted text

    Returns:
        Cleaned text
    """
    import re

    # Remove excessive whitespace
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r' {2,}', ' ', text)

    # Remove special characters that might interfere
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]', '', text)

    # Normalize line endings
    text = text.replace('\r\n', '\n').replace('\r', '\n')

    return text.strip()


if __name__ == "__main__":
    # Quick test
    sample_text = """
    BIODATA

    Name: Priya Sharma
    Age: 27 years
    Height: 5'4"
    Education: MBA from IIM Ahmedabad
    Profession: Product Manager at Google
    """

    print("Sample biodata text extracted successfully!")
    print(clean_extracted_text(sample_text))
