# AI Resume Screener

A Python CLI prototype that extracts information from PDF/DOCX resumes and compares job-related evidence with a supplied job description using the Groq API.

> **Important:** This is an experimental decision-support tool, not an automated hiring system. LLM scores are not calibrated probabilities or objective measures of job performance. A qualified human must review the source resume and every result before making a decision.

## Features

- Accepts a job description as command-line text or a UTF-8 text file.
- Extracts structured job requirements and resume information with Pydantic validation.
- Reads selectable text from PDF and DOCX files.
- Compares job-related skills, experience, education, and responsibilities.
- Reports evidence, missing or unverified skills, and review notes.
- Continues processing other files when an individual resume fails.
- Exports a sortable CSV report.
- Loads the Groq API key at runtime; importing the module does not call the API.

## Tech stack

Python 3.10+, Groq API, Pydantic, pypdf, python-docx, python-dotenv.

## Project structure

```text
AI-Resume-Screener/
├── project1.py
├── resumes/                 # Put PDF/DOCX resumes here
├── sample_resumes/          # Fictional example material
├── tests/
│   └── test_project1.py
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Setup

1. Clone the repository and enter the folder:

   ```bash
   git clone https://github.com/tauqeer-jetcom/AI-Resume-Screener.git
   cd AI-Resume-Screener
   ```

2. Create and activate a virtual environment:

   **Windows PowerShell**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   **macOS/Linux**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Copy `.env.example` to `.env` and add your Groq API key:

   ```env
   GROQ_API_KEY=your_groq_api_key
   GROQ_MODEL=openai/gpt-oss-120b
   ```

   Keep `.env` private. Never commit API keys or real candidate resumes.

5. Add PDF or DOCX files to the existing `resumes/` directory.

## Run

Pass the job description directly:

```bash
python project1.py --job-description "Python engineer with SQL and machine learning experience"
```

Or store the full job description in a UTF-8 text file:

```bash
python project1.py --job-file job_description.txt --resume-dir resumes --output-csv results.csv
```

Options:

- `--job-description`: job description text (mutually exclusive with `--job-file`).
- `--job-file`: path to a UTF-8 text file containing the job description.
- `--resume-dir`: folder containing candidate resumes; defaults to `resumes/`.
- `--output-csv`: report destination; defaults to `results.csv` in the project root.
- `--verbose`: enable debug logging.

Supported formats: `.pdf` and `.docx`. Scanned/image-only PDFs are not supported because OCR has not been added. The program reports when no selectable PDF text is available.

## Tests

Install dependencies, then run:

```bash
python -m unittest discover -s tests -v
```

The tests cover deterministic file-reading and report-export behavior; they do not make live Groq API calls.

## Workflow

1. The LLM extracts a structured job profile.
2. The program extracts text from each PDF/DOCX resume.
3. The LLM maps resume facts into a validated schema.
4. The LLM compares job-related evidence against the job profile.
5. Results are sorted by the returned relevance estimate and exported to CSV.

## Limitations and responsible use

- The model-generated score is subjective and may vary between runs. It is not a probability, validated psychometric measure, or hiring recommendation.
- Do not use the score as an automatic rejection or selection threshold. Human review is required.
- The system may miss information, misread context, or produce biased outputs. Verify every claim against the original resume.
- The prompt instructs the model not to assess protected or sensitive characteristics, but prompt instructions alone cannot guarantee bias-free results.
- Scanned PDFs require OCR, which is not implemented.
- No authentication, database, web interface, encryption-at-rest, or secure multi-user document management is included.
- Only process resumes when you have an appropriate legal basis and permission. Avoid sending personal data to third-party model providers unless your privacy, consent, and organizational requirements permit it. Use synthetic resumes for public demonstrations.

## Author

Tauqeer Ahmed Ansari — [GitHub](https://github.com/tauqeer-jetcom)
