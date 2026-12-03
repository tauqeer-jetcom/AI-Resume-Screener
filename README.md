# AI Resume Screener

An LLM-powered resume screening project that extracts structured information from resumes, compares candidates against a job description, assigns a match score, and ranks candidates.

The current implementation is a Python command-line script. It uses the Groq API for structured extraction and candidate-to-job matching.

## Features

- Extracts job requirements from a job description, including required skills, preferred skills, experience, education, and responsibilities.
- Parses candidate resumes into structured fields such as contact details, skills, experience, education, projects, and certifications.
- Supports **PDF** and **DOCX** resume files.
- Compares each parsed resume with the job requirements and returns a match score with an explanatory details object.
- Sorts candidates by score and prints the top two and bottom two candidates.

## Tech stack

- Python
- Groq API (LLM inference)
- Pydantic (structured data validation and JSON schemas)
- pypdf (PDF text extraction)
- python-docx (DOCX text extraction)
- python-dotenv (environment variable loading)

## Project structure

```text
AI-Resume-Screener/
├── project1.py
├── resumes/
│   └── .gitkeep              # Add PDF or DOCX resumes here
├── sample_resumes/
│   └── sample_resume.md      # Fictional example; documentation/test reference
├── .env                      # Create locally; do not commit
├── .gitignore
└── README.md
```

The repository may contain additional environment or lock files. The script currently lives in `project1.py`.

## Prerequisites

- Python 3.10 or newer
- A Groq API key
- Internet access to call the Groq API

## Setup

1. Clone the repository:

   ```bash
   git clone https://github.com/tauqeer-jetcom/AI-Resume-Screener.git
   cd AI-Resume-Screener
   ```

2. Create and activate a virtual environment:

   **Windows (PowerShell)**

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   **macOS / Linux**

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. Install the dependencies:

   ```bash
   pip install groq pydantic python-dotenv pypdf python-docx
   ```

4. Create a `.env` file in the project root:

   ```env
   GROQ_API_KEY=your_groq_api_key_here
   # Optional: override the default model
   GROQ_MODEL=openai/gpt-oss-120b
   ```

   Keep your real API key private. Never commit the `.env` file or paste API keys into source code.

## Add resumes

Create a folder named `resumes` in the project root and place candidate resumes in it.

Supported formats:

- `.pdf`
- `.docx`

The `sample_resumes/sample_resume.md` file is fictional sample content for reference. The current parser does **not** read Markdown files; convert sample content to PDF or DOCX before placing it in `resumes/`.

Use resumes only when you have an appropriate legal basis and permission to process the personal information they contain. For public demos, use synthetic or consented test resumes.

## Configure the job description

Open `project1.py` and edit the `job_description` text near the top of the file to describe the role you are hiring for. The script asks the LLM to extract a structured job profile from that text.

## Run

From the repository root:

```bash
python project1.py
```

The script processes each supported file in the `resumes/` folder, parses the resume, compares it with the configured job description, and prints candidate scores plus the top-two and bottom-two results.

## How it works

1. **Job analysis:** The LLM extracts the role, required and preferred skills, minimum experience, education requirements, and responsibilities.
2. **Resume text extraction:** The script extracts text from each PDF or DOCX file.
3. **Resume parsing:** The LLM maps resume content into a Pydantic `Resume` model.
4. **Candidate matching:** The LLM compares the structured resume with the structured job profile and returns a score (0–100) and matching details.
5. **Ranking:** Candidates are sorted by score and the top two and bottom two are printed.

## Important limitations

- The current project is a script-based prototype; it does not include a web interface, REST API, database, or deployed service.
- Match scores are LLM-generated assessments, not calibrated probabilities or objective measures of job performance. Human review is required.
- Resume parsing quality depends on text extraction. Scanned/image-only PDFs may need OCR, which is not currently implemented.
- The script includes fixed pauses between API calls and may need retry handling, rate-limit handling, and better error reporting for larger batches.
- The current script expects the `resumes/` directory to exist. Create it before running the script.
- The job description is currently edited directly in the Python source file.

## Responsible use

Use this tool as decision support, not as an automated hiring decision-maker. Review outputs for accuracy, avoid using protected or sensitive characteristics, and ensure hiring decisions remain under qualified human oversight. Do not upload personal resumes to a third-party model provider unless your organization's privacy and consent requirements allow it.

## Future improvements

- Add a command-line interface for supplying job descriptions and input folders.
- Add OCR support for scanned resumes.
- Export structured results to CSV or Excel.
- Add unit tests and sample PDF/DOCX fixtures with synthetic candidate data.
- Add robust API error handling, retries, logging, and configurable rate limits.
- Build a web interface and secure document-handling workflow.

## Author

Tauqeer Ahmed Ansari

GitHub: https://github.com/tauqeer-jetcom
