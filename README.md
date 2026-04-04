# Biodata Matcher - AI-Powered Matrimonial Matching

Extract structured data from biodatas using AI and find compatible matches with hybrid rule-based and semantic matching.

## Features

- **Multi-format extraction**: PDF, DOCX, TXT, and images (JPG, PNG, etc.)
- **Scanned PDF support**: Automatic detection and Vision LLM extraction
- **Rule-based matching**: Category-wise scoring (education, career, values, lifestyle, etc.)
- **Semantic matching**: Vector embeddings with FAISS for intelligent similarity
- **Hybrid scoring**: Combines rule-based and semantic scores for best results
- **Multiple LLM providers**: Google Gemini (FREE), OpenAI, Anthropic, or Ollama (free local)

## Quick Start

### 1. Setup

```bash
cd biodata-matcher

# Install dependencies
pip install -r requirements.txt

# Option 1: Google Gemini (FREE - Recommended!)
# Get free API key from https://aistudio.google.com/apikey
export GOOGLE_API_KEY='your-free-key-here'

# Option 2: Ollama (FREE - runs locally)
# Install from https://ollama.ai or: brew install ollama
ollama pull llama2        # For text extraction
ollama pull llava         # For image/scanned PDF extraction
ollama serve              # Start the server

# Option 3: OpenAI API
export OPENAI_API_KEY='your-key-here'
export OPENAI_BASE_URL='https://api.openai.com/v1'  # Optional

# Option 4: Anthropic API
export ANTHROPIC_API_KEY='your-key-here'
```

### 2. Extract Biodatas

```bash
# Single file (PDF, DOCX, TXT, or image)
python3 src/extraction_service.py path/to/biodata.pdf --provider gemini

# Directory of biodatas
python3 src/extraction_service.py path/to/biodatas_folder/ --provider gemini

# Results saved to output/extracted_biodatas.json
```

### 3. Find Matches

```bash
# Rule-based matching
python3 src/matching_engine.py output/extracted_biodatas.json

# Hybrid matching (rule-based + semantic with vector embeddings)
python3 src/vector_matching.py output/extracted_biodatas.json --provider gemini

# Specify primary profile
python3 src/vector_matching.py output/extracted_biodatas.json --primary profile_0005

# Adjust weights (more semantic, less rule-based)
python3 src/vector_matching.py output/extracted_biodatas.json --rule-weight 0.3 --semantic-weight 0.7
```

## Project Structure

```
biodata-matcher/
├── src/
│   ├── schemas.py           # Pydantic models for structured biodata
│   ├── file_extractor.py    # PDF/DOCX/TXT/Image extraction
│   ├── llm_extractor.py     # LLM-based structured extraction (text & vision)
│   ├── extraction_service.py # Main extraction service with batch processing
│   ├── matching_engine.py   # Rule-based matching engine
│   └── vector_matching.py   # Semantic matching with FAISS embeddings
├── data/
│   └── sample_biodatas/     # Sample biodata files for testing
├── output/                  # Extracted JSON and match results
├── requirements.txt
└── .env                     # API keys configuration
```

## Supported File Formats

| Format | Extension | Method |
|--------|-----------|--------|
| PDF (text-based) | .pdf | Text extraction |
| PDF (scanned) | .pdf | Vision LLM (auto-detected) |
| Word Documents | .docx | Text extraction |
| Text files | .txt, .md | Direct read |
| Images | .jpg, .jpeg, .png, .gif, .bmp, .webp | Vision LLM |

### Scanned PDF & Image Extraction

The system automatically detects scanned PDFs (no text, only images) and uses Vision LLMs:
- **Google Gemini**: Gemini 1.5 Flash (FREE with vision support!)
- **OpenAI**: GPT-4o
- **Anthropic**: Claude Sonnet
- **Ollama**: LLaVA (free, local - `ollama pull llava`)

```bash
# Extract from scanned PDF or image
python3 src/extraction_service.py biodata_scan.pdf --provider gemini
python3 src/extraction_service.py biodata_image.jpg --provider gemini
```

## Extracted Fields

| Category | Fields |
|----------|--------|
| Basic | Name, age, gender, height, location, marital status, mother tongue |
| Education | Degree, field of study, institution, qualifications |
| Career | Profession, designation, company, income, experience |
| Family | Family type, parents' occupation, siblings, values, native place |
| Values | Religion, caste, sub-caste, gothra, spiritual outlook |
| Lifestyle | Diet, drinking, smoking, fitness habits |
| Interests | Hobbies, interests, sports, music, travel |
| Expectations | Partner age, height, education, profession, location preferences |

## Matching Engines

### 1. Rule-Based Matching (`matching_engine.py`)

Direct field comparisons with weighted scoring:

```bash
python3 src/matching_engine.py output/extracted_biodatas.json --primary profile_0001
```

**Features:**
- Gender compatibility check (same gender = no match)
- Category-wise scoring: Education (15%), Career (15%), Family (10%), Values (20%), Lifestyle (15%), Interests (10%), Expectations (10%), Location (5%)
- Detailed breakdown of match factors

### 2. Hybrid Matching (`vector_matching.py`)

Combines rule-based + semantic similarity using vector embeddings:

```bash
python3 src/vector_matching.py output/extracted_biodatas.json --provider openai
```

**Features:**
- FAISS indexing for fast similarity search
- OpenAI text-embedding-3-small for semantic vectors
- Category-wise embeddings (education, career, values, etc.)
- Configurable rule vs semantic weights
- Finds matches even with different wording (e.g., "Software Developer" ≈ "Programmer")

**Output Example:**
```
Primary profile: Neha (profile_0005)

HYBRID MATCH RESULTS (Rule-based + Semantic)
======================================================================
Profile_0001
  Status: MATCH
  Hybrid Score:   80.5%
  Rule Score:     72.0%
  Semantic Score: 88.9%

Priya Sharma (profile_0004)
  Status: MATCH
  Hybrid Score:   67.2%
  Rule Score:     64.8%
  Semantic Score: 69.5%
```

## API Usage

### Extraction

```python
from src.extraction_service import BiodataExtractionService

# Initialize
service = BiodataExtractionService(provider="openai")

# Extract single file (PDF, DOCX, TXT, or image)
result = service.extract_single("biodata.pdf")
print(result.basic.name)
print(result.career.profession)

# Batch extract directory
results = service.extract_directory("./biodatas")
service.save_results(results)
```

### Rule-Based Matching

```python
from src.matching_engine import MatchingEngine, load_biodatas

biodatas = load_biodatas("output/extracted_biodatas.json")
engine = MatchingEngine()

# Match primary against all others
primary = biodatas[0]
matches = engine.match_all(primary, biodatas[1:])

for match in matches:
    print(f"{match.secondary_name}: {match.overall_score:.1f}%")
```

### Hybrid Matching with Vectors

```python
from src.vector_matching import HybridMatchingEngine, load_biodatas

biodatas = load_biodatas("output/extracted_biodatas.json")

# Initialize with custom weights
engine = HybridMatchingEngine(
    provider="openai",
    rule_weight=0.5,
    semantic_weight=0.5
)

# Index all biodatas (generates embeddings)
engine.index_biodatas(biodatas)

# Get matches
primary = biodatas[0]
matches = engine.match_all(primary, biodatas[1:])

for match in matches:
    print(f"{match['secondary_name']}: {match['hybrid_score']:.1f}%")
    print(f"  Rule: {match['rule_score']:.1f}%, Semantic: {match['semantic_score']:.1f}%")
```

## Configuration (.env)

```bash
# Google Gemini Configuration (FREE - Recommended!)
GOOGLE_API_KEY=your-free-api-key  # Get from https://aistudio.google.com/apikey

# OpenAI Configuration
OPENAI_API_KEY=your-api-key
OPENAI_BASE_URL=https://api.openai.com/v1  # Optional, for custom endpoints

# Anthropic Configuration
ANTHROPIC_API_KEY=your-api-key

# Ollama Configuration (for local models)
OLLAMA_BASE_URL=http://localhost:11434/v1
```

## Cost Estimate

| Provider | Extraction | Embeddings |
|----------|------------|------------|
| **Google Gemini** | **FREE** | **FREE** |
| Ollama (local) | FREE | FREE |
| OpenAI GPT-4o-mini | ~$0.0002/biodata | - |
| OpenAI GPT-4o (vision) | ~$0.005/image | - |
| OpenAI Embeddings | - | ~$0.00002/biodata |
| Anthropic Claude Haiku | ~$0.0002/biodata | - |

**Gemini Free Tier Limits:**
- 15 requests per minute
- 1500 requests per day
- Vision support included

## Web Application (Streamlit)

A beautiful web interface for easy biodata matching!

### Run Locally

```bash
# Step 1: Install dependencies
pip install -r requirements.txt

# Step 2: Set up API key (choose one option)

# Option A: Google Gemini (FREE - Recommended!)
# Get free API key from: https://aistudio.google.com/apikey
export GOOGLE_API_KEY='your-free-gemini-key'

# Option B: Use .env file (create if not exists)
echo 'GOOGLE_API_KEY=your-free-gemini-key' > .env

# Step 3: Start the UI
streamlit run app.py

# Step 4: Open browser
# The app will automatically open, or go to: http://localhost:8501
```

### Quick Start Commands

```bash
# Start UI (default port 8501)
streamlit run app.py

# Start UI on custom port
streamlit run app.py --server.port 8080

# Start UI in headless mode (for servers)
streamlit run app.py --server.headless true

# Start UI and open browser automatically
streamlit run app.py --server.headless false
```

### Features
- 📤 Upload primary biodata (person looking for match)
- 📤 Upload multiple secondary biodatas (potential matches)
- ⚙️ Select AI provider (Gemini FREE, OpenAI, or Ollama)
- 📊 Progress tracking during extraction
- 🏆 Ranked match results with compatibility scores
- 💬 Compatibility summary explaining WHY profiles match
- ✅ Strengths and ⚠️ concerns for each match
- 📱 Mobile-friendly interface

### Deploy to Streamlit Cloud (FREE)

1. **Push to GitHub:**
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git remote add origin https://github.com/YOUR_USERNAME/biodata-matcher.git
   git push -u origin main
   ```

2. **Deploy on Streamlit Cloud:**
   - Go to [share.streamlit.io](https://share.streamlit.io)
   - Sign in with GitHub
   - Click "New app"
   - Select your repository: `biodata-matcher`
   - Main file: `app.py`
   - Click "Deploy"

3. **Add Secrets (API Keys):**
   - In Streamlit Cloud, go to your app settings
   - Click "Secrets"
   - Add your API keys (Gemini is FREE!):
     ```toml
     # Recommended: Google Gemini (FREE)
     GOOGLE_API_KEY = "your-free-gemini-key"

     # Or OpenAI (paid)
     OPENAI_API_KEY = "your-api-key-here"
     ```

4. **Share the Link:**
   - Your app will be live at: `https://YOUR_APP_NAME.streamlit.app`
   - Share this link with your mumma!

## Requirements

- Python 3.10+
- Dependencies: See `requirements.txt`
- For Ollama: Install from https://ollama.ai
- For OpenAI/Anthropic: API keys required

## License

MIT License