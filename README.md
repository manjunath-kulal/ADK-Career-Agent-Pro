█ ADK Career Agent Pro // v4.0
"The Anti-Design Career Concierge."
A brutalist, terminal-style AI agent system that automates the job application process using Google's Agent Development Kit (ADK) and Gemini 2.0 Flash.

⚡ **Overview**
Applying for jobs is broken. Career Agent Pro fixes it by deploying a swarm of AI agents to:
- Analyze the gap between your resume and a target job description.
- Calculate a strict "Match Index" (0-100) to gauge eligibility.
- Synthesize a hyper-tailored Cover Letter using the "Hook, Story, Offer" framework.
- Simulate a technical interview with adversarial questioning.
Built for the Kaggle AI Agents Intensive Capstone (Concierge Track).

🛠️ **Architecture**
The system utilizes a Sequential Multi-Agent Architecture powered by Google ADK:

```mermaid
graph LR
	User -->|Resume + Job Data| Manager[Application Manager]
	Manager --> Analyst[Data Analyst Agent]
	Analyst -->|Gap JSON| Writer[Cover Letter Agent]
	Analyst -->|Gap JSON| Coach[Interview Coach Agent]
	Writer -->|Text| User
	Coach -->|Questions| User
```

Engine: Google Gemini 2.0 Flash  
Framework: Google ADK (Agent Development Kit) Python SDK  
Interface: Streamlit (Terminal Mode)

📦 **Installation**
Clone the repository:
```sh
git clone https://github.com/your-username/ADK-Career-Agent-Pro.git
cd ADK-Career-Agent-Pro
```
Install dependencies:
```sh
pip install -r requirements.txt
```
Configure Environment:
Create a `.env` file in the root directory:
```env
GOOGLE_API_KEY="your_gemini_api_key_here"
```

🚀 **Usage**
Run the "Command Center" interface:
```sh
streamlit run app.py
```

**Modes**
- **MANUAL_PASTE (Recommended):** Bypasses anti-bot protections on sites like LinkedIn/Naukri by allowing direct text input.
- **URL_FETCH:** Attempts to scrape job descriptions automatically (best for simple job boards).

🏆 **Kaggle Submission Details**
Track: Concierge Agents  
Key Features:
- Multi-Agent System: 3 specialized agents coordinating tasks.
- Tool Use: Custom Scraper Tool for web data extraction.
- Reliability: "Human-in-the-Loop" fallback for anti-bot protected sites.

📄 **License**
This project is licensed under the CC-BY-SA 4.0 license.
