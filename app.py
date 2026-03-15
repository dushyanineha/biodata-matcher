"""
Biodata Matcher - Streamlit Web Application
A simple UI for extracting biodatas and finding matches.
"""
import os
import sys
import ssl
import httpx
import tempfile
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

import streamlit as st
import json

# Page config
st.set_page_config(
    page_title="Biodata Matcher",
    page_icon="💑",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #FF6B6B;
        text-align: center;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #666;
        text-align: center;
        margin-bottom: 2rem;
    }
    .match-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem;
        border-radius: 15px;
        color: white;
        margin-bottom: 1rem;
    }
    .score-badge {
        background: #4CAF50;
        padding: 0.5rem 1rem;
        border-radius: 20px;
        font-weight: bold;
    }
    .stProgress > div > div > div > div {
        background-color: #FF6B6B;
    }
</style>
""", unsafe_allow_html=True)


def init_session_state():
    """Initialize session state variables."""
    if 'extracted_primary' not in st.session_state:
        st.session_state.extracted_primary = None
    if 'extracted_secondaries' not in st.session_state:
        st.session_state.extracted_secondaries = []
    if 'match_results' not in st.session_state:
        st.session_state.match_results = None
    if 'processing' not in st.session_state:
        st.session_state.processing = False


def save_uploaded_file(uploaded_file) -> str:
    """Save uploaded file to temp directory and return path."""
    temp_dir = tempfile.mkdtemp()
    file_path = os.path.join(temp_dir, uploaded_file.name)
    with open(file_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    return file_path


def extract_biodata(file_path: str, provider: str, biodata_id: str):
    """Extract biodata from file."""
    from extraction_service import BiodataExtractionService

    service = BiodataExtractionService(provider=provider)
    result = service.extract_single(file_path, biodata_id)
    return result


def display_profile(profile, title="Profile"):
    """Display extracted profile in a nice format."""
    st.subheader(title)

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**Basic Info**")
        basic = profile.basic
        st.write(f"**Name:** {basic.name or 'Not specified'}")
        st.write(f"**Age:** {basic.age or 'Not specified'}")
        st.write(f"**Height:** {basic.height or 'Not specified'}")
        st.write(f"**Location:** {basic.location_city or ''}, {basic.location_state or ''}")
        st.write(f"**Marital Status:** {basic.marital_status or 'Not specified'}")

        st.markdown("**Education**")
        st.write(f"{profile.education.text_summary or 'Not specified'}")

        st.markdown("**Career**")
        st.write(f"{profile.career.text_summary or 'Not specified'}")

        st.markdown("**Family**")
        st.write(f"{profile.family.text_summary or 'Not specified'}")

    with col2:
        st.markdown("**Values & Beliefs**")
        st.write(f"**Religion:** {profile.values.religion or 'Not specified'}")
        st.write(f"**Caste:** {profile.values.caste or 'Not specified'}")
        st.write(f"{profile.values.text_summary or ''}")

        st.markdown("**Lifestyle**")
        st.write(f"**Diet:** {profile.lifestyle.diet or 'Not specified'}")
        st.write(f"**Drinking:** {profile.lifestyle.drinking or 'Not specified'}")
        st.write(f"**Smoking:** {profile.lifestyle.smoking or 'Not specified'}")

        st.markdown("**Interests**")
        hobbies = profile.interests.hobbies or []
        if hobbies:
            st.write(", ".join(hobbies[:5]))
        else:
            st.write("Not specified")

        st.markdown("**Partner Expectations**")
        st.write(f"{profile.expectations.text_summary or 'Not specified'}")


def display_match_result(match, rank):
    """Display a single match result."""
    is_match = match.get('is_match', True)

    if is_match:
        hybrid_score = match.get('hybrid_score', 0)
        rule_score = match.get('rule_score', 0)
        semantic_score = match.get('semantic_score', 0)

        # Color based on score
        if hybrid_score >= 80:
            color = "#4CAF50"  # Green
            emoji = "🌟"
        elif hybrid_score >= 60:
            color = "#FF9800"  # Orange
            emoji = "👍"
        else:
            color = "#2196F3"  # Blue
            emoji = "📋"

        st.markdown(f"""
        <div style="background: linear-gradient(135deg, {color}22 0%, {color}44 100%);
                    padding: 1rem; border-radius: 10px; margin-bottom: 1rem;
                    border-left: 5px solid {color};">
            <h3 style="margin: 0;">{emoji} #{rank} {match.get('secondary_name', 'Unknown')}</h3>
            <p style="color: #666; margin: 0.5rem 0;">ID: {match.get('secondary_id', '')}</p>
            <div style="display: flex; gap: 1rem; margin-top: 0.5rem;">
                <span style="background: {color}; color: white; padding: 0.3rem 0.8rem; border-radius: 15px;">
                    <b>Hybrid: {hybrid_score:.1f}%</b>
                </span>
                <span style="background: #666; color: white; padding: 0.3rem 0.8rem; border-radius: 15px;">
                    Rule: {rule_score:.1f}%
                </span>
                <span style="background: #666; color: white; padding: 0.3rem 0.8rem; border-radius: 15px;">
                    Semantic: {semantic_score:.1f}%
                </span>
            </div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div style="background: #ffebee; padding: 1rem; border-radius: 10px; margin-bottom: 1rem;
                    border-left: 5px solid #f44336;">
            <h3 style="margin: 0;">❌ {match.get('secondary_name', 'Unknown')}</h3>
            <p style="color: #f44336; margin: 0.5rem 0;">
                {match.get('rejection_reason', 'Not compatible')}
            </p>
        </div>
        """, unsafe_allow_html=True)


def main():
    """Main application."""
    init_session_state()

    # Header
    st.markdown('<p class="main-header">💑 Biodata Matcher</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">AI-Powered Matrimonial Matching for Finding the Perfect Match</p>', unsafe_allow_html=True)

    # Sidebar configuration
    st.sidebar.header("⚙️ Configuration")

    provider = st.sidebar.selectbox(
        "Select AI Provider",
        options=["gemini", "openai", "ollama"],
        index=0,
        help="Gemini is FREE! OpenAI requires API key. Ollama runs locally."
    )

    if provider == "gemini":
        api_key = st.sidebar.text_input(
            "Google API Key",
            type="password",
            value=os.getenv("GOOGLE_API_KEY", ""),
            help="Get free key from https://aistudio.google.com/apikey"
        )
        if api_key:
            os.environ["GOOGLE_API_KEY"] = api_key

        st.sidebar.success("Gemini is FREE with generous limits!")

    elif provider == "openai":
        api_key = st.sidebar.text_input(
            "OpenAI API Key",
            type="password",
            value=os.getenv("OPENAI_API_KEY", ""),
            help="Enter your OpenAI API key"
        )
        if api_key:
            os.environ["OPENAI_API_KEY"] = api_key

        base_url = st.sidebar.text_input(
            "API Base URL (optional)",
            value=os.getenv("OPENAI_BASE_URL", ""),
            help="Custom API endpoint (leave empty for default)"
        )
        if base_url:
            os.environ["OPENAI_BASE_URL"] = base_url

    st.sidebar.markdown("---")

    # Matching weights
    st.sidebar.header("🎚️ Matching Weights")
    rule_weight = st.sidebar.slider("Rule-based Weight", 0.0, 1.0, 0.5, 0.1)
    semantic_weight = 1.0 - rule_weight
    st.sidebar.write(f"Semantic Weight: {semantic_weight:.1f}")

    st.sidebar.markdown("---")
    st.sidebar.markdown("### 📖 How to use")
    st.sidebar.markdown("""
    1. Upload the **primary biodata** (person looking for match)
    2. Upload **secondary biodatas** (potential matches)
    3. Click **Start Matching**
    4. View results sorted by compatibility
    """)

    # Main content
    tab1, tab2, tab3 = st.tabs(["📤 Upload", "👤 Profiles", "💘 Matches"])

    with tab1:
        st.header("Upload Biodatas")

        col1, col2 = st.columns(2)

        with col1:
            st.subheader("🎯 Primary Biodata")
            st.caption("The person looking for a match")
            primary_file = st.file_uploader(
                "Upload primary biodata",
                type=["pdf", "jpg", "jpeg", "png", "docx", "txt"],
                key="primary_upload",
                help="Upload the biodata of the person looking for a match"
            )

            if primary_file:
                st.success(f"✅ Uploaded: {primary_file.name}")

        with col2:
            st.subheader("👥 Secondary Biodatas")
            st.caption("Potential matches to compare against")
            secondary_files = st.file_uploader(
                "Upload secondary biodatas",
                type=["pdf", "jpg", "jpeg", "png", "docx", "txt"],
                accept_multiple_files=True,
                key="secondary_upload",
                help="Upload multiple biodatas to find matches from"
            )

            if secondary_files:
                st.success(f"✅ Uploaded {len(secondary_files)} file(s)")
                for f in secondary_files:
                    st.write(f"  • {f.name}")

        st.markdown("---")

        # Start matching button
        if primary_file and secondary_files:
            if st.button("🚀 Start Matching", type="primary", use_container_width=True):
                st.session_state.processing = True

                try:
                    # Progress tracking
                    progress_bar = st.progress(0)
                    status_text = st.empty()

                    total_files = 1 + len(secondary_files)
                    current = 0

                    # Extract primary
                    status_text.text("📄 Extracting primary biodata...")
                    primary_path = save_uploaded_file(primary_file)
                    st.session_state.extracted_primary = extract_biodata(
                        primary_path, provider, "primary"
                    )
                    current += 1
                    progress_bar.progress(current / total_files)

                    # Extract secondaries
                    st.session_state.extracted_secondaries = []
                    for i, sec_file in enumerate(secondary_files):
                        status_text.text(f"📄 Extracting secondary biodata {i+1}/{len(secondary_files)}: {sec_file.name}")
                        sec_path = save_uploaded_file(sec_file)
                        sec_biodata = extract_biodata(sec_path, provider, f"secondary_{i+1}")
                        st.session_state.extracted_secondaries.append(sec_biodata)
                        current += 1
                        progress_bar.progress(current / total_files)

                    # Run matching
                    status_text.text("🔍 Finding matches with AI...")

                    from vector_matching import HybridMatchingEngine

                    engine = HybridMatchingEngine(
                        provider=provider,
                        rule_weight=rule_weight,
                        semantic_weight=semantic_weight
                    )

                    all_biodatas = [st.session_state.extracted_primary] + st.session_state.extracted_secondaries
                    engine.index_biodatas(all_biodatas, show_progress=False)

                    st.session_state.match_results = engine.match_all(
                        st.session_state.extracted_primary,
                        st.session_state.extracted_secondaries
                    )

                    progress_bar.progress(1.0)
                    status_text.text("✅ Matching complete!")

                    st.success(f"🎉 Found {len(st.session_state.match_results)} potential matches!")
                    st.balloons()

                except Exception as e:
                    st.error(f"❌ Error: {str(e)}")
                    import traceback
                    st.code(traceback.format_exc())

                finally:
                    st.session_state.processing = False
        else:
            st.info("👆 Please upload both primary and secondary biodatas to start matching")

    with tab2:
        st.header("Extracted Profiles")

        if st.session_state.extracted_primary:
            with st.expander("🎯 Primary Profile", expanded=True):
                display_profile(st.session_state.extracted_primary, "Primary Biodata")
        else:
            st.info("No primary profile extracted yet. Upload and process files first.")

        if st.session_state.extracted_secondaries:
            st.subheader(f"👥 Secondary Profiles ({len(st.session_state.extracted_secondaries)})")
            for i, profile in enumerate(st.session_state.extracted_secondaries):
                with st.expander(f"Profile {i+1}: {profile.basic.name or 'Unknown'}", expanded=False):
                    display_profile(profile, f"Secondary #{i+1}")
        else:
            st.info("No secondary profiles extracted yet.")

    with tab3:
        st.header("Match Results")

        if st.session_state.match_results:
            # Summary stats
            matches = [m for m in st.session_state.match_results if m.get('is_match', True)]
            non_matches = [m for m in st.session_state.match_results if not m.get('is_match', True)]

            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Total Compared", len(st.session_state.match_results))
            with col2:
                st.metric("Compatible", len(matches), delta=None)
            with col3:
                if matches:
                    best_score = max(m.get('hybrid_score', 0) for m in matches)
                    st.metric("Best Match", f"{best_score:.1f}%")

            st.markdown("---")

            # Sort by score
            sorted_results = sorted(
                st.session_state.match_results,
                key=lambda x: (x.get('is_match', True), x.get('hybrid_score', 0)),
                reverse=True
            )

            st.subheader("🏆 Ranked Matches")

            for rank, match in enumerate(sorted_results, 1):
                display_match_result(match, rank)

                # Show detailed breakdown in expander
                if match.get('is_match', True):
                    with st.expander(f"View details for {match.get('secondary_name', 'Unknown')}"):
                        rule_details = match.get('rule_details', {})
                        cat_scores = rule_details.get('category_scores', {})

                        if cat_scores:
                            st.markdown("**Category-wise Scores:**")
                            cols = st.columns(4)
                            categories = list(cat_scores.items())
                            for i, (cat, score) in enumerate(categories):
                                with cols[i % 4]:
                                    st.metric(cat.title(), f"{score:.0f}%")
        else:
            st.info("💡 No match results yet. Upload biodatas and click 'Start Matching' to find matches.")

            # Demo mode
            if st.button("🎮 Try Demo Mode"):
                st.info("Demo mode would show sample results. Upload real biodatas for actual matching!")


if __name__ == "__main__":
    main()
