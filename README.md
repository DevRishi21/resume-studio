# Resume Studio

AI-powered career studio that analyzes your resume against a job description and writes a tailored cover letter.

## Features

- Resume fit score with matched skills and skill gaps
- Structured skills and experience breakdown
- Tailored resume bullet points
- ATS-optimized cover letter with tone matching
- Export to Word (.docx) and JSON

## Tech Stack

Python · Streamlit · LangChain · NVIDIA NIM

## Run Locally

```bash
git clone https://github.com/<your-username>/resume-studio.git
cd resume-studio
python setup.py
```

Add your API key to `.env`:

```dotenv
API_KEY = "your_api_key_here"
MODEL_NAME = "nvidia/nemotron-3-ultra-550b-a55b"
TEMPERATURE = 0.7
BASE_URL = "https://integrate.api.nvidia.com/v1"
```

Start the app:

```bash
streamlit run app.py
```

## Project Structure

```
cv-craft/
├── app.py                # Streamlit UI
├── setup.py              # Environment and dependency setup
├── requirements.txt
├── agents/
│   ├── resume_agent.py
│   └── cover_letter_agent.py
├── utils/
│   ├── file_handler.py
│   └── text_processor.py
└── assets/
    └── favicon.ico
```

## Author

Rishi Swaminathan
