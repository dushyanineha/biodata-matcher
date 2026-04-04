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

        # Show Astro details if available
        if profile.astro:
            st.markdown("**🪷 Kundli Details**")
            astro = profile.astro
            if astro.rashi:
                st.write(f"**Rashi:** {astro.rashi}")
            if astro.nakshatra:
                nakshatra_text = astro.nakshatra
                if astro.nakshatra_pada:
                    nakshatra_text += f" (Pada {astro.nakshatra_pada})"
                st.write(f"**Nakshatra:** {nakshatra_text}")
            if astro.manglik:
                manglik_icon = "⚠️" if astro.manglik.lower() in ["yes", "partial", "anshik"] else "✓"
                st.write(f"**Manglik:** {manglik_icon} {astro.manglik}")

            # Show birth details if available
            if astro.date_of_birth or astro.time_of_birth or astro.place_of_birth:
                st.markdown("**📅 Birth Details**")
                if astro.date_of_birth:
                    st.write(f"**Date of Birth:** {astro.date_of_birth}")
                if astro.time_of_birth:
                    st.write(f"**Time of Birth:** {astro.time_of_birth}")
                if astro.place_of_birth:
                    st.write(f"**Place of Birth:** {astro.place_of_birth}")


def display_match_result(match, rank):
    """Display a single match result."""
    is_match = match.get('is_match', True)

    if is_match:
        hybrid_score = match.get('hybrid_score', 0)
        rule_score = match.get('rule_score', 0)
        semantic_score = match.get('semantic_score', 0)
        compatibility = match.get('compatibility', {})

        # Get compatibility info
        rating = compatibility.get('rating', 'Unknown')
        comp_emoji = compatibility.get('emoji', '📋')
        summary = compatibility.get('summary', '')
        strengths = compatibility.get('strengths', [])
        concerns = compatibility.get('concerns', [])

        # Color based on score
        if hybrid_score >= 80:
            color = "#4CAF50"  # Green
        elif hybrid_score >= 60:
            color = "#FF9800"  # Orange
        else:
            color = "#2196F3"  # Blue

        # Get Guna Milan data if available
        guna_milan = match.get('guna_milan')
        guna_display = ""
        if guna_milan:
            guna_points = guna_milan.get('total_points', 0)
            guna_max = guna_milan.get('max_points', 36)
            guna_color = "#9C27B0" if guna_points >= 18 else "#FF5722"
            guna_display = f"""
                <span style="background: {guna_color}; color: white; padding: 0.3rem 0.8rem; border-radius: 15px;">
                    🪷 Guna: {guna_points}/{guna_max}
                </span>
            """

        st.markdown(f"""
        <div style="background: linear-gradient(135deg, {color}22 0%, {color}44 100%);
                    padding: 1rem; border-radius: 10px; margin-bottom: 1rem;
                    border-left: 5px solid {color};">
            <h3 style="margin: 0;">{comp_emoji} #{rank} {match.get('secondary_name', 'Unknown')}</h3>
            <p style="color: #666; margin: 0.3rem 0; font-size: 0.9rem;">ID: {match.get('secondary_id', '')}</p>
            <p style="color: {color}; font-weight: bold; margin: 0.5rem 0; font-size: 1.1rem;">{rating}</p>
            <p style="color: #444; margin: 0.5rem 0; font-style: italic;">{summary}</p>
            <div style="display: flex; gap: 1rem; margin-top: 0.5rem; flex-wrap: wrap;">
                <span style="background: {color}; color: white; padding: 0.3rem 0.8rem; border-radius: 15px;">
                    <b>Score: {hybrid_score:.1f}%</b>
                </span>
                <span style="background: #666; color: white; padding: 0.3rem 0.8rem; border-radius: 15px;">
                    Rule: {rule_score:.1f}%
                </span>
                <span style="background: #666; color: white; padding: 0.3rem 0.8rem; border-radius: 15px;">
                    AI: {semantic_score:.1f}%
                </span>
                {guna_display}
            </div>
        </div>
        """, unsafe_allow_html=True)

        # Show strengths and concerns in columns
        if strengths or concerns:
            col1, col2 = st.columns(2)
            with col1:
                if strengths:
                    st.markdown("**✅ Strengths:**")
                    for s in strengths:
                        st.markdown(f"- {s}")
            with col2:
                if concerns:
                    st.markdown("**⚠️ Points to Discuss:**")
                    for c in concerns:
                        st.markdown(f"- {c}")
            st.markdown("---")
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
    tab1, tab2, tab3, tab4 = st.tabs(["📤 Upload", "👤 Profiles", "💘 Matches", "🪷 Quick Kundli Match"])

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

                    # Try hybrid matching (rule + semantic), fall back to rule-only if embeddings fail
                    try:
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
                    except Exception as embed_error:
                        # Fall back to rule-based matching only (no embeddings needed)
                        status_text.text("⚠️ Embeddings unavailable, using rule-based matching...")
                        st.warning(f"Semantic matching unavailable ({str(embed_error)[:50]}...). Using rule-based matching only.")

                        from matching_engine import MatchingEngine

                        rule_engine = MatchingEngine()
                        rule_matches = rule_engine.match_all(
                            st.session_state.extracted_primary,
                            st.session_state.extracted_secondaries
                        )

                        # Convert to hybrid format for display compatibility
                        st.session_state.match_results = []
                        for match in rule_matches:
                            st.session_state.match_results.append({
                                "primary_id": match.primary_id,
                                "secondary_id": match.secondary_id,
                                "primary_name": match.primary_name,
                                "secondary_name": match.secondary_name,
                                "is_match": match.is_match,
                                "rejection_reason": match.rejection_reason,
                                "hybrid_score": match.overall_score,
                                "rule_score": match.overall_score,
                                "semantic_score": 0,  # Not available
                                "rule_details": match.to_dict(),
                                "compatibility": {
                                    "rating": "Good Match" if match.overall_score >= 60 else "Moderate Match",
                                    "emoji": "👍" if match.overall_score >= 60 else "🤔",
                                    "summary": f"Rule-based compatibility score: {match.overall_score:.1f}%",
                                    "strengths": [],
                                    "concerns": ["Semantic matching unavailable - using rule-based only"],
                                }
                            })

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

                        # Show Guna Milan details if available
                        guna_milan = match.get('guna_milan')
                        if guna_milan:
                            st.markdown("---")
                            st.markdown("### 🪷 Kundli Match (Guna Milan)")

                            total = guna_milan.get('total_points', 0)
                            max_pts = guna_milan.get('max_points', 36)
                            level = guna_milan.get('compatibility_level', '')

                            # Color coding for Guna score
                            if total >= 28:
                                guna_color = "🟢"
                            elif total >= 18:
                                guna_color = "🟡"
                            else:
                                guna_color = "🔴"

                            st.markdown(f"**{guna_color} Total: {total}/{max_pts} points ({guna_milan.get('percentage', 0)}%)**")
                            st.markdown(f"**Verdict:** {level}")

                            # Show koota breakdown
                            st.markdown("**Koota-wise Breakdown:**")
                            kootas = guna_milan.get('kootas', [])
                            if kootas:
                                koota_cols = st.columns(4)
                                for i, koota in enumerate(kootas):
                                    with koota_cols[i % 4]:
                                        k_name = koota.get('name', '')
                                        k_points = koota.get('points', 0)
                                        k_max = koota.get('max_points', 0)
                                        k_icon = "✅" if k_points >= k_max * 0.5 else "⚠️"
                                        st.metric(
                                            f"{k_icon} {k_name}",
                                            f"{k_points}/{k_max}"
                                        )

                            # Show warnings/doshas
                            warnings = guna_milan.get('warnings', [])
                            if warnings:
                                st.markdown("**⚠️ Doshas/Warnings:**")
                                for w in warnings:
                                    st.warning(w)
                        else:
                            st.markdown("---")
                            st.info("🪷 Guna Milan not available - Rashi/Nakshatra data not found in biodatas")
        else:
            st.info("💡 No match results yet. Upload biodatas and click 'Start Matching' to find matches.")

            # Demo mode
            if st.button("🎮 Try Demo Mode"):
                st.info("Demo mode would show sample results. Upload real biodatas for actual matching!")

    # Tab 4: Quick Kundli Match
    with tab4:
        st.header("🪷 Quick Kundli Match (Guna Milan)")
        st.markdown("**Enter Rashi/Nakshatra OR birth details to calculate compatibility**")
        st.markdown("*No biodata upload needed - just enter the astro details!*")

        # Import astro matching
        from astro_matching import calculate_guna_milan, RASHIS, NAKSHATRAS, RASHI_ENGLISH, get_astro_from_birth_details, SWISSEPH_AVAILABLE

        # Create display options for Rashis (Hindi + English)
        rashi_options = ["-- Select Rashi --"] + [f"{r} ({RASHI_ENGLISH.get(r, '')})" for r in RASHIS]
        nakshatra_options = ["-- Select Nakshatra --"] + NAKSHATRAS

        # Input mode selection
        input_mode = st.radio(
            "Input Method",
            options=["Direct (Rashi/Nakshatra)", "Calculate from Birth Details"],
            horizontal=True,
            help="Choose whether to enter Rashi/Nakshatra directly or calculate from birth date/time/place"
        )

        col1, col2 = st.columns(2)

        if input_mode == "Direct (Rashi/Nakshatra)":
            # Original direct input mode
            with col1:
                st.subheader("👤 Person 1 (Bride/Groom)")

                rashi1_display = st.selectbox(
                    "Rashi (Moon Sign)",
                    options=rashi_options,
                    key="kundli_rashi1"
                )
                rashi1 = rashi1_display.split(" (")[0] if rashi1_display != "-- Select Rashi --" else None

                nakshatra1 = st.selectbox(
                    "Nakshatra (Birth Star)",
                    options=nakshatra_options,
                    key="kundli_nakshatra1"
                )
                nakshatra1 = nakshatra1 if nakshatra1 != "-- Select Nakshatra --" else None

                name1 = st.text_input("Name (optional)", key="kundli_name1", placeholder="Enter name")

            with col2:
                st.subheader("👤 Person 2 (Potential Match)")

                rashi2_display = st.selectbox(
                    "Rashi (Moon Sign)",
                    options=rashi_options,
                    key="kundli_rashi2"
                )
                rashi2 = rashi2_display.split(" (")[0] if rashi2_display != "-- Select Rashi --" else None

                nakshatra2 = st.selectbox(
                    "Nakshatra (Birth Star)",
                    options=nakshatra_options,
                    key="kundli_nakshatra2"
                )
                nakshatra2 = nakshatra2 if nakshatra2 != "-- Select Nakshatra --" else None

                name2 = st.text_input("Name (optional)", key="kundli_name2", placeholder="Enter name")

            # Store calculated flags
            calculated1 = False
            calculated2 = False

        else:
            # Birth details input mode
            if not SWISSEPH_AVAILABLE:
                st.warning("⚠️ Swiss Ephemeris library not installed. Install with: `pip install pyswisseph geopy`")
                st.info("Falling back to Direct input mode.")
                # Set defaults to avoid errors
                rashi1 = rashi2 = nakshatra1 = nakshatra2 = None
                name1 = name2 = ""
                calculated1 = calculated2 = False
            else:
                with col1:
                    st.subheader("👤 Person 1 (Bride/Groom)")
                    name1 = st.text_input("Name (optional)", key="kundli_name1_birth", placeholder="Enter name")
                    dob1 = st.text_input("Date of Birth *", key="kundli_dob1", placeholder="DD/MM/YYYY (e.g., 15/03/1995)")
                    tob1 = st.text_input("Time of Birth *", key="kundli_tob1", placeholder="HH:MM AM/PM (e.g., 10:30 AM)")
                    pob1 = st.text_input("Place of Birth", key="kundli_pob1", placeholder="City (e.g., Mumbai)")

                with col2:
                    st.subheader("👤 Person 2 (Potential Match)")
                    name2 = st.text_input("Name (optional)", key="kundli_name2_birth", placeholder="Enter name")
                    dob2 = st.text_input("Date of Birth *", key="kundli_dob2", placeholder="DD/MM/YYYY (e.g., 20/08/1993)")
                    tob2 = st.text_input("Time of Birth *", key="kundli_tob2", placeholder="HH:MM AM/PM (e.g., 2:15 PM)")
                    pob2 = st.text_input("Place of Birth", key="kundli_pob2", placeholder="City (e.g., Delhi)")

                # Initialize values
                rashi1 = rashi2 = nakshatra1 = nakshatra2 = None
                calculated1 = calculated2 = False

        st.markdown("---")

        # Calculate button
        if st.button("🪷 Calculate Guna Milan", type="primary", use_container_width=True):
            # Handle birth details mode - calculate rashi/nakshatra first
            if input_mode == "Calculate from Birth Details" and SWISSEPH_AVAILABLE:
                # Calculate for Person 1
                if dob1 and tob1:
                    astro1 = get_astro_from_birth_details(dob1, tob1, pob1)
                    if astro1:
                        rashi1 = astro1.get('rashi')
                        nakshatra1 = astro1.get('nakshatra')
                        calculated1 = True
                        st.success(f"✅ Person 1: Calculated Rashi = **{rashi1}**, Nakshatra = **{nakshatra1}**")
                    else:
                        st.error("❌ Could not calculate astro details for Person 1. Check date/time format.")

                # Calculate for Person 2
                if dob2 and tob2:
                    astro2 = get_astro_from_birth_details(dob2, tob2, pob2)
                    if astro2:
                        rashi2 = astro2.get('rashi')
                        nakshatra2 = astro2.get('nakshatra')
                        calculated2 = True
                        st.success(f"✅ Person 2: Calculated Rashi = **{rashi2}**, Nakshatra = **{nakshatra2}**")
                    else:
                        st.error("❌ Could not calculate astro details for Person 2. Check date/time format.")

            if not rashi1 or not rashi2:
                if input_mode == "Calculate from Birth Details":
                    st.error("Please enter Date and Time of Birth for both persons.")
                else:
                    st.error("Please select Rashi for both persons to calculate Guna Milan.")
            else:
                # Calculate Guna Milan
                result = calculate_guna_milan(rashi1, nakshatra1, rashi2, nakshatra2)

                if result:
                    # Display results
                    st.markdown("---")
                    st.subheader("📊 Guna Milan Results")

                    # Names display
                    person1_name = name1 if name1 else "Person 1"
                    person2_name = name2 if name2 else "Person 2"
                    st.markdown(f"**{person1_name}** ↔ **{person2_name}**")

                    # Score display with color
                    total = result.total_points
                    max_pts = result.max_points
                    percentage = (total / max_pts) * 100

                    if total >= 28:
                        score_color = "#4CAF50"  # Green
                        score_emoji = "🟢"
                    elif total >= 21:
                        score_color = "#8BC34A"  # Light green
                        score_emoji = "🟢"
                    elif total >= 18:
                        score_color = "#FF9800"  # Orange
                        score_emoji = "🟡"
                    elif total >= 14:
                        score_color = "#FF5722"  # Deep orange
                        score_emoji = "🟠"
                    else:
                        score_color = "#f44336"  # Red
                        score_emoji = "🔴"

                    st.markdown(f"""
                    <div style="background: linear-gradient(135deg, {score_color}22 0%, {score_color}44 100%);
                                padding: 2rem; border-radius: 15px; text-align: center;
                                border: 3px solid {score_color};">
                        <h1 style="margin: 0; color: {score_color};">{score_emoji} {total}/{max_pts}</h1>
                        <h3 style="margin: 0.5rem 0; color: {score_color};">{result.compatibility_level}</h3>
                        <p style="color: #666; font-size: 1.1rem;">({percentage:.1f}% compatibility)</p>
                    </div>
                    """, unsafe_allow_html=True)

                    # Interpretation
                    st.markdown("### 📖 Interpretation")
                    if total >= 28:
                        st.success("**Excellent Match!** This is a highly compatible match. Marriage is strongly recommended.")
                    elif total >= 21:
                        st.success("**Very Good Match!** Strong compatibility. Marriage can be considered with confidence.")
                    elif total >= 18:
                        st.info("**Good Match.** Above the recommended threshold of 18. Marriage can proceed.")
                    elif total >= 14:
                        st.warning("**Average Match.** Below ideal threshold. Consult an astrologer for remedies.")
                    else:
                        st.error("**Not Recommended.** Significant compatibility issues. Seek professional astrological advice.")

                    # Koota breakdown
                    st.markdown("### 🔢 Koota-wise Breakdown")

                    koota_cols = st.columns(4)
                    for i, koota in enumerate(result.kootas):
                        with koota_cols[i % 4]:
                            k_icon = "✅" if koota.points >= koota.max_points * 0.5 else "⚠️"
                            st.metric(
                                label=f"{k_icon} {koota.name}",
                                value=f"{koota.points}/{koota.max_points}",
                                help=koota.description
                            )

                    # Koota details table
                    st.markdown("### 📋 Detailed Analysis")
                    koota_data = []
                    for koota in result.kootas:
                        status = "✅ Good" if koota.points >= koota.max_points * 0.5 else "⚠️ Low"
                        koota_data.append({
                            "Koota": koota.name,
                            "Points": f"{koota.points}/{koota.max_points}",
                            "Status": status,
                            "Details": koota.description
                        })

                    st.table(koota_data)

                    # Warnings/Doshas
                    if result.warnings:
                        st.markdown("### ⚠️ Doshas & Warnings")
                        for warning in result.warnings:
                            st.warning(warning)

                        st.info("💡 **Note:** Doshas can often be remedied through specific rituals or matching with another Dosha. Consult a qualified astrologer for personalized advice.")

                    # Missing data notice
                    if not nakshatra1 or not nakshatra2:
                        st.info("💡 **Tip:** For more accurate results, provide Nakshatra (birth star) for both persons. Currently, some Kootas are calculated with limited data.")

                    # Note about calculated values
                    if calculated1 or calculated2:
                        calc_persons = []
                        if calculated1:
                            calc_persons.append("Person 1")
                        if calculated2:
                            calc_persons.append("Person 2")
                        st.info(f"ℹ️ Rashi/Nakshatra for {' and '.join(calc_persons)} was calculated from birth details using astronomical calculations (Lahiri Ayanamsa). For most accurate results, verify with a professional astrologer.")

                else:
                    st.error("Could not calculate Guna Milan. Please check the input values.")

        # Reference guide
        with st.expander("📚 Reference: What is Guna Milan?"):
            st.markdown("""
            **Guna Milan** (also called Ashtakoot Milan) is a traditional Hindu astrological method to assess
            compatibility between prospective bride and groom based on their birth charts.

            ### The 8 Kootas (Ashtakoot):

            | Koota | Max Points | Significance |
            |-------|------------|--------------|
            | **Varna** | 1 | Spiritual/ego compatibility |
            | **Vashya** | 2 | Mutual attraction & control |
            | **Tara** | 3 | Birth star compatibility & luck |
            | **Yoni** | 4 | Physical & sexual compatibility |
            | **Graha Maitri** | 5 | Mental & intellectual compatibility |
            | **Gana** | 6 | Temperament & behavior match |
            | **Bhakoot** | 7 | Love, family welfare & finances |
            | **Nadi** | 8 | Health & genetic compatibility |

            ### Scoring Guide:
            - **28-36**: Excellent match - Highly recommended
            - **21-27**: Very good match - Recommended
            - **18-20**: Good match - Can proceed
            - **14-17**: Average - Consult astrologer
            - **Below 14**: Not recommended

            ### Common Doshas:
            - **Nadi Dosha**: Same Nadi - Health/progeny concerns
            - **Bhakoot Dosha**: 6-8, 9-5, 2-12 positions - Financial/relationship issues
            - **Gana Dosha**: Deva-Rakshasa mismatch - Temperament conflicts

            *Note: This is a traditional assessment tool. Modern marriages consider many other factors.*
            """)


if __name__ == "__main__":
    main()
