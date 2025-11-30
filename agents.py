"""
agents.py

Core agent logic for the Career Agent Pro application.
This module defines the AI agents that process resumes and job descriptions.

Architecture:
    - Inherits from google.adk.agents.Agent to maintain ADK compatibility.
    - Uses google.generativeai (standard SDK) for robust execution.
    - Implements a sequential multi-agent workflow managed by ApplicationManagerAgent.
"""

import os
import json
import uuid
import logging
from typing import Dict, List, Union, Any, Optional

from dotenv import load_dotenv
from pydantic import ConfigDict, Field
from google.adk.agents import Agent
from google.adk.sessions import Session
import google.generativeai as genai

# Custom tool import
from custom_tools import ScraperTool

# --- Configuration & Setup ---
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Constants
API_KEY = os.getenv("GOOGLE_API_KEY")
GEMINI_MODEL_NAME = "gemini-2.0-flash"
DEFAULT_APP_NAME = "ADK-Career-Agent-Pro"
DEFAULT_USER_ID = "local_user_001"

# Safety settings to prevent blocking legitimate resume content
# Resumes often contain PII (Personal Identifiable Information) which can trigger strict filters.
SAFETY_SETTINGS = [
    {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_NONE"},
    {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_NONE"},
    {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_NONE"},
    {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_NONE"},
]

# Initialize Gemini SDK
if API_KEY:
    genai.configure(api_key=API_KEY)
else:
    logger.warning("GOOGLE_API_KEY not found. Agents will likely fail.")


# --- Base Agent Logic ---

class DataAnalystAgent(Agent):
    """
    Agent responsible for analyzing the gap between a resume and a job description.
    
    Attributes:
        session (Session): The ADK session object for state management.
        scraper (ScraperTool): Tool for fetching job description text from URLs.
    """
    # Pydantic configuration to allow arbitrary types (like Session)
    session: Session = Field(..., exclude=True)
    model_config = ConfigDict(extra='allow')

    def __init__(self, name: str, session: Session):
        """
        Initialize the DataAnalystAgent.

        Args:
            name (str): The unique name of the agent.
            session (Session): The shared session context.
        """
        super().__init__(name=name, session=session)
        self.scraper = ScraperTool()

    def run(self, resume_text: str, job_url: str) -> Dict[str, Any]:
        """
        Executes the analysis workflow.

        Args:
            resume_text (str): The content of the user's resume.
            job_url (str): The URL or manual text of the job description.

        Returns:
            dict: A dictionary containing matched skills, missing skills, and the match score.
        """
        logger.info(f"DataAnalystAgent starting analysis for job: {job_url[:50]}...")

        # Step 1: Retrieve Job Description Text
        if job_url.startswith("MANUAL_INPUT:"):
            jd_text = job_url.replace("MANUAL_INPUT:", "")
        else:
            # Attempt to scrape the provided URL
            jd_text = self.scraper.run(job_url)

        # Step 2: Validate Input Quality
        if not jd_text or len(jd_text) < 50:
             logger.warning("Job description text is empty or too short.")
             return {
                "matched_skills": ["ERROR: Job Data Empty"], 
                "missing_skills": ["Please use Manual Paste Mode"], 
                "match_score": 0, 
                "_raw_jd": "Error"
            }
        
        # Step 3: Construct Prompt
        # Uses strict instructions and temperature 0.0 to ensure logical consistency
        prompt = (
            "You are a strict Data Analyst. Perform a Skill Gap Analysis.\n"
            f"<RESUME>\n{resume_text}\n</RESUME>\n"
            f"<JOB_DESCRIPTION>\n{jd_text}\n</JOB_DESCRIPTION>\n"
            "Output keys: 'matched_skills' (list), 'missing_skills' (list), 'match_score' (int)."
        )
        
        # Step 4: Execute LLM Call
        try:
            model = genai.GenerativeModel(
                GEMINI_MODEL_NAME, 
                generation_config={"response_mime_type": "application/json", "temperature": 0.0}, 
                safety_settings=SAFETY_SETTINGS
            )
            response = model.generate_content(prompt)
            gap_json = json.loads(response.text)
        except Exception as e:
            logger.error(f"DataAnalystAgent failed: {e}")
            return {
                "matched_skills": ["SYSTEM FAILURE"], 
                "missing_skills": [f"Error: {str(e)}"], 
                "match_score": 0, 
                "_raw_jd": jd_text[:500]
            }
        
        # Attach raw JD for downstream agents to reference context
        gap_json["_raw_jd"] = jd_text
        logger.info("DataAnalystAgent analysis complete.")
        return gap_json


class CoverLetterAgent(Agent):
    """
    Agent responsible for drafting a tailored cover letter.
    """
    session: Session = Field(..., exclude=True)
    model_config = ConfigDict(extra='allow')

    def __init__(self, name: str, session: Session):
        super().__init__(name=name, session=session)

    def run(self, gap_json: dict, resume_text: str) -> str:
        """
        Generates a cover letter based on the analysis and original resume.

        Args:
            gap_json (dict): The output from the DataAnalystAgent (contains gaps and raw JD).
            resume_text (str): The original resume text for context extraction (Name, Email, etc.).

        Returns:
            str: The full text of the generated cover letter.
        """
        logger.info("CoverLetterAgent starting generation...")
        jd_text = gap_json.get("_raw_jd", "")
        
        prompt = (
            "Act as a professional Career Coach. Write a tailored Cover Letter.\n"
            "CRITICAL FORMATTING RULES:\n"
            "1. Extract Name, Email, Phone from <RESUME>. Use them in the header.\n"
            "2. Extract Company Name from <JOB_DESCRIPTION>.\n"
            "3. DO NOT use placeholders like '[Your Name]'. Fill in the real data.\n"
            "4. Use the 'Hook, Story, Offer' structure.\n\n"
            f"<RESUME>\n{resume_text}\n</RESUME>\n\n"
            f"<JOB_DESCRIPTION>\n{jd_text}\n</JOB_DESCRIPTION>\n\n"
            f"<MISSING_SKILLS>\n{json.dumps(gap_json.get('missing_skills', []))}\n</MISSING_SKILLS>"
        )
        
        try:
            model = genai.GenerativeModel(
                GEMINI_MODEL_NAME, 
                safety_settings=SAFETY_SETTINGS
            )
            response = model.generate_content(prompt)
            logger.info("CoverLetterAgent generation complete.")
            return response.text
        except Exception as e:
            logger.error(f"CoverLetterAgent failed: {e}")
            return f"Error generating letter: {e}"


class InterviewCoachAgent(Agent):
    """
    Agent responsible for generating strategic interview prep questions.
    """
    session: Session = Field(..., exclude=True)
    model_config = ConfigDict(extra='allow')

    def __init__(self, name: str, session: Session):
        super().__init__(name=name, session=session)

    def run(self, gap_json: dict) -> List[str]:
        """
        Generates interview questions based on identifying weaknesses/gaps.

        Args:
            gap_json (dict): The analysis results containing missing skills.

        Returns:
            list: A list of interview questions (strings).
        """
        logger.info("InterviewCoachAgent starting generation...")
        prompt = (
            f"Generate 5 tough interview questions based on these missing skills: "
            f"{json.dumps(gap_json.get('missing_skills', []))}. Output JSON Array."
        )
        
        try:
            model = genai.GenerativeModel(
                GEMINI_MODEL_NAME, 
                generation_config={"response_mime_type": "application/json"}, 
                safety_settings=SAFETY_SETTINGS
            )
            response = model.generate_content(prompt)
            logger.info("InterviewCoachAgent generation complete.")
            return json.loads(response.text)
        except Exception as e:
            logger.error(f"InterviewCoachAgent failed: {e}")
            # Fallback questions if generation or parsing fails
            return [
                "Describe a time you learned a new technology quickly.", 
                "Why this role?",
                "How do you handle technical ambiguity?"
            ]


# --- Orchestrator ---

class ApplicationManagerAgent:
    """
    Main orchestrator that manages the lifecycle of the application process.
    Initializes the session and delegates tasks to specialized sub-agents.
    """
    def __init__(self):
        # Initialize Shared Session State
        self.session = Session(
            id=str(uuid.uuid4()), 
            appName=DEFAULT_APP_NAME, 
            userId=DEFAULT_USER_ID
        )
        
        # Initialize Sub-Agents
        self.data_analyst = DataAnalystAgent(name="DataAnalyst", session=self.session)
        self.cover_letter = CoverLetterAgent(name="CoverLetter", session=self.session)
        self.interview_coach = InterviewCoachAgent(name="InterviewCoach", session=self.session)

    def run(self, resume_text: str, job_url: str) -> Dict[str, Any]:
        """
        Runs the full agent pipeline.

        1. Data Analyst analyzes the resume vs job description.
        2. Cover Letter Agent drafts the application.
        3. Interview Coach prepares prep material.

        Returns:
            dict: Consolidated output from all agents.
        """
        logger.info("ApplicationManagerAgent starting pipeline...")
        
        # Phase 1: Analysis
        gap_json = self.data_analyst.run(resume_text, job_url)
        
        # Phase 2: Generation (Parallelizable in future versions)
        cover_letter = self.cover_letter.run(gap_json, resume_text)
        interview_questions = self.interview_coach.run(gap_json)
        
        logger.info("ApplicationManagerAgent pipeline complete.")
        return {
            "gap_json": gap_json, 
            "cover_letter": cover_letter, 
            "interview_questions": interview_questions
        }