"""
app.py

"ZERO UI" / TERMINAL MODE V4.

Features:
    - [FIX] 429 Quota Handling (Retries).
    - [FIX] Text Wrapping (Readable Markdown).
    - [FIX] Salary Formatting (Currency Aware).
    - [FIX] Eligibility (Verdict Format).
    - Optimized structure and helper functions.
"""

import streamlit as st
import time
import os
import logging
import google.generativeai as genai
from dotenv import load_dotenv
from agents import ApplicationManagerAgent

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

load_dotenv()

# --- 1. CONFIG ---
st.set_page_config(
    page_title="agent_v4.0",
    page_icon="█",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- 2. TERMINAL CSS ---
st.markdown("""
<style>
    /* Global Monospace */
    html, body, [class*="css"], button, input, textarea {
        font-family: 'Courier New', Courier, monospace !important;
        background-color: #0d0d0d;
        color: #c0c0c0;
    }

    /* Input/Output Areas */
    .stTextArea textarea {
        background-color: #111 !important;
        color: #00ff41 !important;
        border: 1px solid #333 !important;
    }
    
    /* Buttons */
    div.stButton > button {
        background-color: #000 !important;
        color: #00ff41 !important;
        border: 1px solid #00ff41 !important;
        text-transform: uppercase;
        font-weight: bold;
        padding: 10px;
    }
    div.stButton > button:hover {
        box-shadow: 0 0 10px #00ff41;
        color: white !important;
    }

    /* Headings */
    h1, h2, h3 {
        color: #fff !important;
        border-bottom: 1px solid #333;
        padding-bottom: 10px;
    }
    
    /* Metrics Box */
    div[data-testid="metric-container"] {
        border: 1px solid #333;
        padding: 10px;
        background-color: #111;
    }
    
    /* READABLE TEXT BLOCKS (Fix for "stuffed" text) */
    .readable-text {
        font-family: 'Courier New', Courier, monospace;
        white-space: pre-wrap; /* Preserves newlines but wraps text */
        word-wrap: break-word;
        background-color: #111;
        padding: 20px;
        border: 1px solid #333;
        color: #e0e0e0;
        line-height: 1.6;
    }
    
    /* HIDE STREAMLIT CHROME */
    header, footer {visibility: hidden;}
</style>
""", unsafe_allow_html=True)

# --- 3. HELPER FUNCTIONS ---

def quick_generate(prompt: str, use_search: bool = False, retries: int = 3) -> str:
    """
    Helper for ad-hoc generation with RETRY LOGIC for 429 errors.

    Args:
        prompt (str): The input prompt for the model.
        use_search (bool): Whether to use Google Search grounding.
        retries (int): Number of times to retry on failure.

    Returns:
        str: The generated text response.
    """
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        return "ERROR: API_KEY_MISSING"
    
    genai.configure(api_key=api_key)
    
    # Use a model known for stability
    model = genai.GenerativeModel("gemini-2.0-flash")
    # Lower temperature for strict/blunt tasks
    config = genai.types.GenerationConfig(temperature=0.1)
    
    for attempt in range(retries):
        try:
            if use_search:
                try:
                    # Attempt search if requested
                    tools = [{"google_search": {}}]
                    response = model.generate_content(prompt, tools=tools, generation_config=config)
                    return response.text
                except Exception as e:
                    logger.warning(f"Search tool failed, falling back to normal generation: {e}")
                    # Fallback to normal gen if search fails (common in some regions/keys)
                    response = model.generate_content(prompt, generation_config=config)
                    return response.text
            else:
                response = model.generate_content(prompt, generation_config=config)
                return response.text
        except Exception as e:
            logger.error(f"Generation attempt {attempt + 1} failed: {e}")
            # Check for Quota Error (429)
            if "429" in str(e) and attempt < retries - 1:
                wait_time = 2 ** (attempt + 1)
                time.sleep(wait_time) # Exponential backoff: 2s, 4s, 8s...
                continue
            return f"EXECUTION_FAILURE: {str(e)}"
    return "EXECUTION_FAILURE: Max retries exceeded."

# --- 4. HEADER ---
st.markdown("## // CAREER_AGENT_PRO_V4 //")
st.markdown("`> SYSTEM_STATUS: ONLINE`")
st.markdown("---")

# --- 5. INPUTS ---
c1, c2 = st.columns(2)

with c1:
    st.markdown("### [1] RESUME_DATA")
    resume_text = st.text_area("Paste Resume Here", height=300, label_visibility="collapsed", placeholder="> PASTE_RESUME_BUFFER...")

with c2:
    st.markdown("### [2] TARGET_DATA")
    input_type = st.radio("SOURCE:", ["MANUAL_TEXT", "URL_LINK"], label_visibility="collapsed", horizontal=True)
    
    target_input = ""
    if input_type == "URL_LINK":
        job_url = st.text_input("URL:", label_visibility="collapsed", placeholder="https://...")
        if job_url: target_input = job_url
    else:
        job_text = st.text_area("Job Description", height=250, label_visibility="collapsed", placeholder="> PASTE_JOB_DESCRIPTION...")
        if job_text: target_input = f"MANUAL_INPUT:{job_text}"

# --- 6. ACTION ---
st.markdown("<br>", unsafe_allow_html=True)
run_btn = st.button("[ INITIATE_SEQUENCE ]", type="primary", use_container_width=True)

# --- 7. OUTPUTS ---
if run_btn:
    if not resume_text or not target_input:
        st.error(">> ERROR: NULL_INPUT_DETECTED")
    else:
        # TABS (Defined early to prevent scope errors)
        t1, t2, t3, t4, t5, t6 = st.tabs(["[ ANALYSIS ]", "[ COVER_LETTER ]", "[ ELIGIBILITY ]", "[ SALARY ]", "[ NETWORK ]", "[ DEBUG ]"])
        
        # Init Vars
        outputs = {}
        gap = {}
        score = 0
        cold_dm = "N/A"
        salary = "N/A"
        eligibility = "N/A"

        try:
            with st.status(">> EXECUTING AGENT SWARM...", expanded=True) as status:
                st.write(">> AGENT_1: PARSING VECTORS...")
                manager = ApplicationManagerAgent()
                outputs = manager.run(resume_text, target_input)
                
                st.write(">> AGENT_2: CALCULATING METRICS...")
                gap = outputs.get("gap_json", {})
                score = gap.get("match_score", 0)
                
                st.write(">> AGENT_3: GENERATING SUPPLEMENTARY INTEL...")
                
                # AD-HOC CALLS (Improved Prompts)
                
                # 1. Cold DM
                cold_dm = quick_generate(f"Write a 200 char LinkedIn DM to a recruiter. Resume: {resume_text[:2000]}. Job: {target_input[:1000]}")
                
                # 2. Eligibility (The Blunt Version)
                eligibility_prompt = f"""
                Act as a ruthless hiring manager. Check if this candidate is eligible for this job.
                Resume: {resume_text[:3000]}
                Job: {target_input[:3000]}
                
                Output format:
                ### VERDICT: [ELIGIBLE / NOT ELIGIBLE]
                
                **Why:**
                * [Reason 1]
                * [Reason 2]
                
                **Bottom Line:**
                [One brutal sentence summary]
                """
                eligibility = quick_generate(eligibility_prompt)
                
                # 3. Salary (Currency Aware)
                salary_prompt = f"""
                Identify the location of this job.
                Then, estimate the base salary range for this specific role title in that location.
                IMPORTANT: Use the local currency symbol (e.g. ₹ for India, $ for US).
                Output ONLY the range and location.
                Example: ₹18,00,000 - ₹25,00,000 (Bangalore)
                JD: {target_input[:3000]}
                """
                salary = quick_generate(salary_prompt, use_search=True)
                
                status.update(label=">> PROCESS_COMPLETE", state="complete", expanded=False)

            # METRICS ROW
            m1, m2, m3 = st.columns(3)
            with m1: st.metric("MATCH INDEX", f"{score}/100")
            with m2: st.metric("SALARY EST", salary.strip())
            with m3: st.metric("RATIO", f"{len(gap.get('matched_skills', []))} MATCH / {len(gap.get('missing_skills', []))} MISS")

            st.markdown("---")

            # OUTPUT TABS
            with t1:
                st.markdown("`> MATCHED:`")
                st.success(str(gap.get("matched_skills", [])))
                st.markdown("`> MISSING:`")
                st.warning(str(gap.get("missing_skills", [])))

            with t2:
                # READABLE COVER LETTER (Wrapping Fixed)
                letter = outputs.get("cover_letter", "")
                st.markdown("`> GENERATED_DOCUMENT:`")
                st.markdown(f'<div class="readable-text">{letter}</div>', unsafe_allow_html=True)
                st.markdown("<br>", unsafe_allow_html=True)
                st.download_button("DOWNLOAD .TXT", letter, file_name="Cover_Letter.txt")

            with t3:
                # BLUNT ELIGIBILITY
                st.markdown(eligibility)

            with t4:
                st.info(salary)

            with t5:
                st.code(cold_dm, language="text")

            with t6:
                st.json(gap)

        except Exception as e:
            logger.error(f"System failure: {e}")
            st.error(f">> SYSTEM_FAILURE: {e}")