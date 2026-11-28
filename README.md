# Smart Resume Screening and Skill Matching Platform

A local educational prototype based on the uploaded MCA mini-project report.

## Features
- PDF and DOCX resume upload
- File type, empty-file and 5 MB validation
- Text extraction with PyMuPDF and python-docx
- Rule-based skill identification with aliases
- Predefined roles and custom required skills
- Matching and missing-skill analysis
- Transparent match percentage
- Candidate profile sections and recommendations
- Dashboard UI inspired by the report's expected screens

## Requirements
- Python 3.10+
- Visual Studio Code
- Internet connection for the first package installation

## Run on Windows
```powershell
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

## Run on macOS / Linux
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Open http://127.0.0.1:8000

API documentation: http://127.0.0.1:8000/docs

## Notes and limitations
- Skill detection is dictionary/keyword based, not a trained AI model.
- Profile section extraction is heuristic and must be checked against the source resume.
- Scanned PDFs are not OCR processed.
- Data is processed in memory; this prototype does not save resumes or analysis history.
- The percentage measures detected required-skill overlap only. It is not a hiring probability or a complete measure of candidate suitability.
