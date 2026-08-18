import os
from pathlib import Path
import time

from dotenv import load_dotenv
from groq import Groq
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(dotenv_path=BASE_DIR / ".env")

my_api_key = os.getenv("GROQ_API_KEY") or os.getenv("groq_api_key")
if not my_api_key:
    raise ValueError("API key not found. Please set the 'GROQ_API_KEY' or 'groq_api_key' variable in the project .env file.")

client = Groq(api_key=my_api_key)
#llama-3.3-70b-versatile
# Groq model names change over time. The old llama-3.3-70b-versatile id is not available
# for this account, so we use a model that is actually exposed by this API key.
model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")


job_description = """Description 
          Role: AI Engineer, Required_skills: Python programming, Machine learning algorithms, 
          Deep learning frameworks (PyTorch or TensorFlow), REST API development, SQL databases, 
          Git version control. Preferred_skills: Generative AI architecture (LLMs, RAG, LangChain), 
          Vector databases (Pinecone, Chroma), Cloud deployment (AWS, GCP, or Azure), CI/CD pipelines, 
          Docker containerization. minimum_experience: 2+ years of professional software engineering 
          or data science experience. Education_Requirements: Bachelor's degree in Computer Science, 
          Data Science, Mathematics, or a related quantitative field. Responsibilities: Design and 
          build production-ready AI applications, implement machine learning models, 
          develop automated data pipelines, collaborate with cross-functional software teams, and 
          monitor model performance in cloud environments."""

class JobD(BaseModel):
    Role: str
    Required_skills: list[str]
    Preferred_skills: list[str]
    minimum_experience: float | None
    Education_Requirements: list[str]
    Responsibilities: list[str]

schema = JobD.model_json_schema()

system_prompt = f'''
you are a expert hr assistant.

your job is to analyze the job description and extract structured information from them.

return only valid json matching the following schema:
{schema}

important:
do not return the schema itself.
do not return fields like "porperties", "titles", "or "type".
fill the scheme with actual information extracted from the job description.

if the minimum experience is not mentioned, return null.
if information for a list is missing, return an empty list.
do not invent information. 
'''

user_prompt = f'''
analyze the following job description:
{job_description}
'''

message_system = {
    "role": "system",
    "content": system_prompt
}

message_user = {
    "role": "user",
    "content": user_prompt
}

messages = [message_system, message_user]

response_format = {
    "type": "json_object"
}

response = client.chat.completions.create(model=model, messages=messages, response_format=response_format)
answer = response.choices[0].message.content

print("Extracted Job Description:", answer)

import json
raw_json = answer
data_file = json.loads(raw_json)
job_description = JobD(**data_file)
job = job_description

print(job_description.Role)
print(job_description.Required_skills)
print(job_description.Preferred_skills)
print(job_description.minimum_experience)
print(job_description.Education_Requirements)
print(job_description.Responsibilities)


#parse real
class MatchResult(BaseModel):
    score: float
    details: dict
    
class Experience(BaseModel):
    company:str | None=None
    role:str | None=None
    duration:str | None=None
    description: str | None=None
    skills_used: list[str] =[]
    
class Resume(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None

    total_experience_years: float | None = None

    skills: list[str] = []
    experiences: list[Experience] = []
    education: list[str] = []
    projects: list[str] = []
    certifications: list[str] = []
    
resume_schema = Resume.model_json_schema()

def final_score(job, resume):
    match_schema = MatchResult.model_json_schema()
    prompt = f'''
    you are a Hr recruiter
    
    compare the candidate's resume with the job description
    
    JOB DESCRIPTION:
    {job.model_dump_json(indent=2)}
    
    CANDIDATE RESUME:
    {resume.model_dump_json(indent=2)}
    Return JSON matching this schema:
    
    {match_schema}
    
    Give me:
    
    1. Candidate name
    2. Matching Skills
    3. Missing important skills
    4. Whether experience requirement is met 
    5. Overall match percentage from 0 to 100
    6. A Short final verdict
    
    keep the response concise and easy to read. 
    '''
    
    message = {
        "role":"user",
        "content":prompt
    }
    
    messages = [message]
    
    response_format = {
        "type":"json_object"
    }
    
    response = client.chat.completions.create(model=model, messages=messages, response_format=response_format)
    
    data = json.loads(response.choices[0].message.content)
    return MatchResult(**data)

def parse_resume(resume_text):
    system_prompt = f'''
    you are expert resume parser.
    
    exetract information from the resume based on its meaning,
    not only based on exaxt section headings.
    
    different resumes may use different headings.
    
    for example:
    -Experience
    -Professional Experience
    -Work History
    -Employment
    -Internships
    
    they may all contain relevent experience. 
    
    Skills may also apear in the skills section, work experience,
    internships or projects.  
    
    return ONLY valid JSON matching this schema:
    
    {resume_schema}
    
    Important rules:
    
    1. Do not invent information. 
    2. if a value is not available, return null. 
    3. if a list has no information, return an empty list. 
    4. Include internships inside experiences. 
    5. Extract skills mentioned across the entire resume. 
    '''
    user_prompt = f'''
    parse the following resume: 
    
    {resume_text}
    '''
    

    message_system = {
        "role":"system",
        "content":system_prompt
    }
    
    message = {
        "role":"user",
        "content":user_prompt
    }


    messages = [message_system, message]
    
    response_format = {
        "type":"json_object"
    }


    response = client.chat.completions.create(model=model, messages=messages, response_format=response_format)
    raw_output = response.choices[0].message.content
    data = json.loads(raw_output)
    resume = Resume(**data)
    return resume

from pypdf import PdfReader
from docx import Document
def read_pdf(file_path):
    reader = PdfReader(file_path)
    text = ""
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text + "\n"
    return text 

def read_docx(file_path):
    doc = Document(file_path)
    text = ""
    for paragraph in doc.paragraphs:
        if paragraph.text.strip():
            text += paragraph.text + "\n"

    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text.strip():
                    text += cell.text + "\n"
    return text

def read_resume(file_path):
    if file_path.suffix.lower() == ".pdf":
        return read_pdf(file_path)
    elif file_path.suffix.lower() == ".docx":
        return read_docx(file_path)
    else:
        return None     
    
    
resume_folder = Path("resumes")
all_results = []
for file_path in resume_folder.iterdir():
     if file_path.suffix.lower() not in [".pdf",".docx"]:
         continue
     print("\n processing:", file_path.name)
     resume_text = read_resume(file_path)
     parsed_resume = parse_resume(resume_text)
     time.sleep(5)
     result = final_score(job, parsed_resume)
     time.sleep(5)
     print("Score: ", result.score)
     all_results.append({
        "name": parsed_resume.name,
        "score": result.score,
        "details": result.details
    })
     
all_results.sort(
    key=lambda candidate: candidate["score"],
    reverse=True
)

top_2 = all_results[:2]
worst_2 = all_results[-2:]

print("TOP 2 Candidates")
for candidate in top_2:
    
    print(
        candidate["name"],
        "-",
        candidate["score"],
        "%"
    )
    
    print(candidate["details"])
    
print("lowest 2 candidates")
for candidate in worst_2:
    
    print(
        candidate["name"],
        "-",
        candidate["score"],
        "%"
    )
    
    print(candidate["details"])
     