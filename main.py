from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
import re
import fitz
from docx import Document
from io import BytesIO

app = FastAPI(title="Smart Resume Screening and Skill Matching Platform")
BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

SKILL_ALIASES = {
    "Python": ["python", "python 3"],
    "Java": ["java"],
    "JavaScript": ["javascript", "js"],
    "FastAPI": ["fastapi", "fast api"],
    "Django": ["django"],
    "Flask": ["flask"],
    "REST API": ["rest api", "restful api", "rest services", "restful services"],
    "SQL": ["sql", "structured query language", "mysql", "postgresql"],
    "MySQL": ["mysql"],
    "PostgreSQL": ["postgresql", "postgres"],
    "MongoDB": ["mongodb", "mongo db"],
    "React": ["react", "reactjs", "react.js"],
    "Node.js": ["node.js", "nodejs"],
    "HTML": ["html"],
    "CSS": ["css"],
    "Machine Learning": ["machine learning", "ml"],
    "Data Analysis": ["data analysis", "data analytics"],
    "Communication": ["communication", "communication skills"],
    "Problem Solving": ["problem solving", "problem-solving"],
    "Git": ["git", "github", "gitlab"],
    "Docker": ["docker"],
    "Linux": ["linux"],
    "Selenium": ["selenium", "selenium webdriver"],
    "Playwright": ["playwright"],
    "pytest": ["pytest", "py.test"],
    "API Testing": ["api testing", "postman", "rest assured"],
    "Java Spring Boot": ["spring boot", "springboot"],
    "C++": ["c++"],
    "AWS": ["aws", "amazon web services"],
    "Unit Testing": ["unit testing", "unit tests"],
}

JOB_ROLES = {
    "Python Backend Developer": ["Python", "FastAPI", "REST API", "SQL", "Git", "Unit Testing"],
    "QA Automation Engineer": ["Python", "Selenium", "Playwright", "pytest", "API Testing", "Git"],
    "Java Developer": ["Java", "Java Spring Boot", "REST API", "SQL", "Git", "Unit Testing"],
    "Frontend Developer": ["HTML", "CSS", "JavaScript", "React", "Git"],
    "Full Stack Developer": ["HTML", "CSS", "JavaScript", "React", "Node.js", "SQL", "Git"],
    "Data Analyst": ["Python", "SQL", "Data Analysis", "Communication", "Problem Solving"],
}

RECOMMENDATIONS = {
    "Python": "Practise Python fundamentals, functions, OOP and data structures.",
    "FastAPI": "Build REST endpoints, request validation and API documentation using FastAPI.",
    "REST API": "Learn HTTP methods, status codes, authentication and API design.",
    "SQL": "Practise joins, subqueries, grouping, indexes and database design.",
    "Git": "Practise branching, merging, pull requests and conflict resolution.",
    "Unit Testing": "Learn pytest, fixtures, assertions and mocking.",
    "Selenium": "Practise browser automation, locators, waits and Page Object Model.",
    "Playwright": "Build browser automation tests with fixtures and assertions.",
    "pytest": "Practise fixtures, parametrization and test organization.",
    "API Testing": "Practise API validation with Postman or automated API tests.",
    "Java": "Study Java OOP, collections, exceptions and core language features.",
    "Java Spring Boot": "Build REST services with Spring Boot and dependency injection.",
    "HTML": "Practise semantic HTML and accessible page structure.",
    "CSS": "Practise responsive layouts, Flexbox and Grid.",
    "JavaScript": "Study ES6, asynchronous programming and DOM interactions.",
    "React": "Build reusable components and practise hooks and state management.",
    "Node.js": "Build server-side applications and REST APIs with Node.js.",
    "Data Analysis": "Practise data cleaning, visualization and exploratory analysis.",
    "Machine Learning": "Study supervised learning, model evaluation and feature engineering.",
    "Docker": "Learn images, containers, Dockerfiles and Compose.",
    "AWS": "Explore core AWS services, IAM, compute and storage.",
    "Linux": "Practise shell commands, permissions, processes and networking.",
}

def extract_text_from_pdf(data: bytes) -> str:
    try:
        doc = fitz.open(stream=data, filetype="pdf")
        return "\n".join(page.get_text("text") for page in doc)
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Could not read this PDF. It may be corrupted or password-protected.") from exc

def extract_text_from_docx(data: bytes) -> str:
    try:
        doc = Document(BytesIO(data))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                paragraphs.append(" ".join(cell.text for cell in row.cells))
        return "\n".join(paragraphs)
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Could not read this DOCX file.") from exc

def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()

def find_skills(text: str):
    lower = text.lower()
    found = []
    for canonical, aliases in SKILL_ALIASES.items():
        for alias in aliases:
            pattern = r"(?<![a-z0-9+#.])" + re.escape(alias.lower()) + r"(?![a-z0-9+#.])"
            if re.search(pattern, lower):
                found.append(canonical)
                break
    return sorted(set(found))

def extract_section(text: str, headings):
    lines = [line.strip(" •\t-") for line in text.splitlines() if line.strip()]
    active = False
    collected = []
    all_headings = [
        "education", "academic details", "skills", "technical skills", "core competencies",
        "experience", "work experience", "professional experience", "employment history",
        "projects", "academic projects", "certifications", "certificates", "summary",
        "professional summary", "career objective"
    ]
    for line in lines:
        key = re.sub(r"[^a-z ]", "", line.lower()).strip()
        is_heading = any(key == h or key.startswith(h + " ") for h in all_headings)
        if any(key == h or key.startswith(h + " ") for h in headings):
            active = True
            continue
        if active and is_heading:
            break
        if active:
            collected.append(line)
    return collected[:8]

def make_profile(text: str, skills):
    # Section extraction is heuristic; show the original text so users can verify it.
    education = extract_section(text, ["education", "academic details"])
    experience = extract_section(text, ["experience", "work experience", "professional experience", "employment history"])
    projects = extract_section(text, ["projects", "academic projects"])
    certifications = extract_section(text, ["certifications", "certificates"])
    return {
        "education": education,
        "experience": experience,
        "projects": projects,
        "certifications": certifications,
        "skills": skills,
        "text_preview": text[:4500]
    }

@app.get("/")
def home():
    return FileResponse(STATIC_DIR / "index.html")

@app.get("/api/job-roles")
def get_job_roles():
    return {
        role: {"required_skills": skills}
        for role, skills in JOB_ROLES.items()
    }

@app.get("/api/health")
def health():
    return {"status": "ok", "message": "Smart Resume Screening API is running"}

@app.post("/api/analyse")
async def analyse_resume(
    resume: UploadFile = File(...),
    job_role: str = Form(...),
    custom_skills: str = Form("")
):
    filename = resume.filename or "resume"
    extension = Path(filename).suffix.lower()
    if extension not in [".pdf", ".docx"]:
        raise HTTPException(status_code=400, detail="Unsupported file format. Please upload PDF or DOCX.")
    data = await resume.read()
    if not data:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")
    if len(data) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File size exceeds the 5 MB limit.")

    text = extract_text_from_pdf(data) if extension == ".pdf" else extract_text_from_docx(data)
    text = normalize_text(text)
    if len(text) < 20:
        raise HTTPException(
            status_code=400,
            detail="Very little readable text was found. This may be a scanned PDF; OCR is not included in this prototype."
        )

    candidate_skills = find_skills(text)
    if job_role == "Custom Requirements":
        required = [x.strip() for x in custom_skills.split(",") if x.strip()]
        if not required:
            raise HTTPException(status_code=400, detail="Enter at least one custom required skill.")
    else:
        required = JOB_ROLES.get(job_role)
        if not required:
            raise HTTPException(status_code=400, detail="Please select a valid job role.")

    # Canonicalize user-provided custom requirements where possible.
    canonical_lookup = {alias.lower(): canonical for canonical, aliases in SKILL_ALIASES.items()
                        for alias in [canonical] + aliases}
    required = list(dict.fromkeys(canonical_lookup.get(s.lower(), s) for s in required))
    candidate_set = set(candidate_skills)
    required_set = set(required)
    matching = sorted(candidate_set & required_set)
    missing = sorted(required_set - candidate_set)
    percentage = round((len(matching) / len(required_set)) * 100) if required_set else 0
    recommendations = [
        {"skill": skill, "suggestion": RECOMMENDATIONS.get(skill, f"Explore a beginner course and build a small practical project using {skill}.")}
        for skill in missing
    ]
    profile = make_profile(text, candidate_skills)

    return {
        "status": "completed",
        "filename": filename,
        "job_role": job_role,
        "required_skills": required,
        "profile": profile,
        "matching_skills": matching,
        "missing_skills": missing,
        "match_percentage": percentage,
        "recommendations": recommendations,
        "notice": "A skill not detected in the resume may still be possessed by the candidate. This score measures detected keyword overlap, not hiring suitability."
    }

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
