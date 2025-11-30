"""
agents.py
FINAL ROBUST VERSION.
1. Inherits from ADK classes (Architecture).
2. Uses standard 'google.generativeai' (Execution).
"""

import os
import json
import uuid 
from dotenv import load_dotenv
from pydantic import ConfigDict, Field
from google.adk.agents import Agent
from google.adk.sessions import Session
import google.generativeai as genai
from custom_tools import ScraperTool

load_dotenv()

API_KEY = os.getenv("GOOGLE_API_KEY")
GEMINI_MODEL = "gemini-2.0-flash" 

DEFAULT_APP_NAME = "ADK-Career-Agent-Pro"
DEFAULT_USER_ID = "local_user_001"

if API_KEY:
    genai.configure(api_key=API_KEY)

SAFETY_SETTINGS = [
    {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_NONE"},
    {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_NONE"},
    {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_NONE"},
    {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_NONE"},
]

class DataAnalystAgent(Agent):
    session: Session = Field(..., exclude=True)
    model_config = ConfigDict(extra='allow')

    def __init__(self, name: str, session: Session):
        super().__init__(name=name, session=session)
        self.scraper = ScraperTool()

    def run(self, resume_text: str, job_url: str) -> dict:
        if job_url.startswith("MANUAL_INPUT:"):
            jd_text = job_url.replace("MANUAL_INPUT:", "")
        else:
            jd_text = self.scraper.run(job_url)

        if len(jd_text) < 50:
             return {"matched_skills": ["ERROR: Job Data Empty"], "missing_skills": ["Please use Manual Paste Mode"], "match_score": 0, "_raw_jd": "Error"}
        
        prompt = (
            "You are a strict Data Analyst. Perform a Skill Gap Analysis.\n"
            f"<RESUME>\n{resume_text}\n</RESUME>\n"
            f"<JOB_DESCRIPTION>\n{jd_text}\n</JOB_DESCRIPTION>\n"
            "Output keys: 'matched_skills' (list), 'missing_skills' (list), 'match_score' (int)."
        )
        
        try:
            model = genai.GenerativeModel(GEMINI_MODEL, generation_config={"response_mime_type": "application/json"}, safety_settings=SAFETY_SETTINGS)
            response = model.generate_content(prompt)
            gap_json = json.loads(response.text)
        except Exception as e:
            return {"matched_skills": ["SYSTEM FAILURE"], "missing_skills": [f"Error: {str(e)}"], "match_score": 0, "_raw_jd": jd_text[:500]}
        
        gap_json["_raw_jd"] = jd_text
        return gap_json

class CoverLetterAgent(Agent):
    session: Session = Field(..., exclude=True)
    model_config = ConfigDict(extra='allow')

    def __init__(self, name: str, session: Session):
        super().__init__(name=name, session=session)

    def run(self, gap_json: dict, resume_text: str) -> str:
        jd_text = gap_json.get("_raw_jd", "")
        
        prompt = (
            "Act as a professional Career Coach. Write a tailored Cover Letter.\n"
            "CRITICAL FORMATTING RULES:\n"
            "1. Extract Name, Email, Phone from <RESUME>. Use them in the header.\n"
            "2. Extract Company Name from <JOB_DESCRIPTION>.\n"
            "3. DO NOT use placeholders like '[Your Name]'. Fill in the real data found in the resume.\n"
            "4. Use the 'Hook, Story, Offer' structure.\n\n"
            f"<RESUME>\n{resume_text}\n</RESUME>\n\n"
            f"<JOB_DESCRIPTION>\n{jd_text}\n</JOB_DESCRIPTION>\n\n"
            f"<MISSING_SKILLS>\n{json.dumps(gap_json.get('missing_skills', []))}\n</MISSING_SKILLS>"
        )
        
        try:
            model = genai.GenerativeModel(GEMINI_MODEL, safety_settings=SAFETY_SETTINGS)
            response = model.generate_content(prompt)
            return response.text
        except Exception as e:
            return f"Error generating letter: {e}"

class InterviewCoachAgent(Agent):
    session: Session = Field(..., exclude=True)
    model_config = ConfigDict(extra='allow')

    def __init__(self, name: str, session: Session):
        super().__init__(name=name, session=session)

    def run(self, gap_json: dict) -> list:
        prompt = f"Generate 5 tough interview questions based on these missing skills: {json.dumps(gap_json.get('missing_skills', []))}. Output JSON Array."
        try:
            model = genai.GenerativeModel(GEMINI_MODEL, generation_config={"response_mime_type": "application/json"}, safety_settings=SAFETY_SETTINGS)
            response = model.generate_content(prompt)
            return json.loads(response.text)
        except Exception:
            return ["Describe a time you learned a new technology quickly.", "Why this role?"]

class ApplicationManagerAgent:
    def __init__(self):
        self.session = Session(id=str(uuid.uuid4()), appName=DEFAULT_APP_NAME, userId=DEFAULT_USER_ID)
        self.data_analyst = DataAnalystAgent(name="DataAnalyst", session=self.session)
        self.cover_letter = CoverLetterAgent(name="CoverLetter", session=self.session)
        self.interview_coach = InterviewCoachAgent(name="InterviewCoach", session=self.session)

    def run(self, resume_text: str, job_url: str):
        gap_json = self.data_analyst.run(resume_text, job_url)
        cover_letter = self.cover_letter.run(gap_json, resume_text)
        interview_questions = self.interview_coach.run(gap_json)
        return {"gap_json": gap_json, "cover_letter": cover_letter, "interview_questions": interview_questions}