"""Generate hiring-focused sample data about Aniket Mishra (multi-format)."""
from __future__ import annotations

import os
from datetime import date

# Ensure the data/sample directory exists
SAMPLE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "sample")
os.makedirs(SAMPLE_DIR, exist_ok=True)

TODAY = date.today().isoformat()


PROFILE = {
    "name": "Aniket Mishra",
    "location": "Bengaluru, India",
    "current_role": "Software Engineer, Accenture (2024–Present)",
    "education": "B.Tech in Information Technology, Odisha University of Technology and Research (OUTR), Bhubaneswar",
    "portfolio_site": "https://www.aniketmishra.work",
    "github": "https://github.com/yeppAniket",
    "linkedin": "https://www.linkedin.com/in/aniketmishra717/",
    "leetcode": "https://leetcode.com/aniketmishra717/",
    "email": "aniketmishra717@gmail.com",
    "headline": "Software Engineer focused on AI-powered products, RAG systems, and modern web.",
    "work_highlight": (
        "Built production-oriented backend features and AI/RAG experiments; see portfolio and GitHub for details."
    ),
}


PROJECTS = [
    {
        "name": "Quick Insight (Chrome Extension)",
        "type": "Browser extension",
        "pitch": "Quick summarization/insights directly in the browser.",
        "links": "See portfolio site and GitHub for the latest.",
    },
    {
        "name": "Discuss (Chat App)",
        "type": "App",
        "pitch": "A chat-focused product experiment (hiring-relevant: realtime + UX).",
        "links": "See portfolio site and GitHub for the latest.",
    },
    {
        "name": "ToonShortsAI",
        "type": "AI app",
        "pitch": "AI-assisted short-form content generation concept.",
        "links": "GitHub: https://github.com/yeppAniket (pinned repos may include it)",
    },
    {
        "name": "FrontPage.ai",
        "type": "AI app",
        "pitch": "AI-oriented project concept focused on content/front-page experiences.",
        "links": "See portfolio site and GitHub for the latest.",
    },
    {
        "name": "Extract fashion trends from social media",
        "type": "ML/NLP",
        "pitch": "Extract signals/trends from social content; includes dataset notes and approach.",
        "links": "GitHub: https://github.com/yeppAniket/Extract-fashion-trends-from-social-media",
    },
    {
        "name": "Snake Game",
        "type": "Game",
        "pitch": "Classic snake game implementation (fun + fundamentals).",
        "links": "See portfolio site and GitHub for the latest.",
    },
]


SKILLS = [
    ("AI / RAG", "RAG pipelines, retrieval, chunking, grounding, vector databases"),
    ("Backend", "FastAPI, APIs, async IO, data processing"),
    ("Data", "SQL, SQLite, data modeling, ETL-style pipelines"),
    ("Search", "Hybrid retrieval (dense + BM25), ranking/fusion"),
    ("Dev", "Docker, local dev workflows, testing"),
]

def _fallback_path(path: str) -> str:
    root, ext = os.path.splitext(path)
    return f"{root}_{TODAY}{ext}"


def create_xlsx():
    """Create a profile spreadsheet (hiring-focused)."""
    from openpyxl import Workbook

    wb = Workbook()

    # Sheet 1: Candidate Summary
    ws = wb.active
    ws.title = "Candidate Summary"
    ws.append(["Field", "Value"])
    ws.append(["Name", PROFILE["name"]])
    ws.append(["Location", PROFILE["location"]])
    ws.append(["Current Role", PROFILE["current_role"]])
    ws.append(["Education", PROFILE["education"]])
    ws.append(["Headline", PROFILE["headline"]])
    ws.append(["Work Highlight", PROFILE["work_highlight"]])
    ws.append(["Portfolio", PROFILE["portfolio_site"]])
    ws.append(["GitHub", PROFILE["github"]])
    ws.append(["LinkedIn", PROFILE["linkedin"]])
    ws.append(["LeetCode", PROFILE["leetcode"]])
    ws.append(["Email", PROFILE["email"]])
    ws.append(["Generated", TODAY])

    # Sheet 2: Experience
    ws2 = wb.create_sheet("Experience")
    ws2.append(["Company", "Role", "Start", "End", "Highlights"])
    ws2.append(
        [
            "Accenture",
            "Software Engineer",
            "2024",
            "Present",
            PROFILE["work_highlight"],
        ]
    )

    # Sheet 3: Projects
    ws3 = wb.create_sheet("Projects")
    ws3.append(["Project", "Type", "Pitch", "Links"])
    for p in PROJECTS:
        ws3.append([p["name"], p["type"], p["pitch"], p["links"]])

    # Sheet 4: Skills
    ws4 = wb.create_sheet("Skills")
    ws4.append(["Category", "Notes"])
    for category, notes in SKILLS:
        ws4.append([category, notes])

    # Sheet 5: Hiring Q&A (answerable via RAG)
    ws5 = wb.create_sheet("Hiring Q&A")
    ws5.append(["Question", "Answer"])
    ws5.append(
        [
            "Where is Aniket based?",
            PROFILE["location"],
        ]
    )
    ws5.append(
        [
            "What is Aniket's current role?",
            PROFILE["current_role"],
        ]
    )
    ws5.append(
        [
            "What kind of work does Aniket want to do?",
            "AI-powered products, RAG systems, and modern web engineering.",
        ]
    )
    ws5.append(
        [
            "What is a notable highlight from Aniket's work?",
            PROFILE["work_highlight"],
        ]
    )

    path = os.path.join(SAMPLE_DIR, "aniket_mishra_profile.xlsx")
    try:
        wb.save(path)
        print(f"Created: {path}")
    except PermissionError:
        alt = _fallback_path(path)
        wb.save(alt)
        print(f"Created (fallback): {alt}")


def create_docx():
    """Create a resume-style DOCX."""
    from docx import Document

    doc = Document()

    doc.add_heading(f"{PROFILE['name']} — Resume Snapshot", level=0)
    doc.add_paragraph(PROFILE["headline"])
    doc.add_paragraph(f"Location: {PROFILE['location']}")
    doc.add_paragraph(f"Email: {PROFILE['email']}")
    doc.add_paragraph(f"GitHub: {PROFILE['github']}")
    doc.add_paragraph(f"Portfolio: {PROFILE['portfolio_site']}")
    doc.add_paragraph(f"Generated: {TODAY}")

    doc.add_heading("Summary", level=1)
    doc.add_paragraph(PROFILE["headline"])
    doc.add_paragraph("Focus areas: RAG, retrieval, agentic workflows, and clean product engineering.")

    doc.add_heading("Experience", level=1)
    doc.add_heading("Accenture — Software Engineer (2024–Present)", level=2)
    doc.add_paragraph(PROFILE["work_highlight"])

    doc.add_heading("Projects (selected)", level=1)
    for p in PROJECTS:
        doc.add_heading(p["name"], level=2)
        doc.add_paragraph(f"Type: {p['type']}")
        doc.add_paragraph(f"Pitch: {p['pitch']}")
        doc.add_paragraph(f"Links: {p['links']}")

    doc.add_heading("Skills", level=1)
    for category, notes in SKILLS:
        doc.add_heading(category, level=2)
        doc.add_paragraph(notes)

    doc.add_heading("Education", level=1)
    doc.add_paragraph(PROFILE["education"])

    doc.add_heading("Links", level=1)
    doc.add_paragraph(f"Portfolio: {PROFILE['portfolio_site']}")
    doc.add_paragraph(f"GitHub: {PROFILE['github']}")
    doc.add_paragraph(f"LinkedIn: {PROFILE['linkedin']}")
    doc.add_paragraph(f"LeetCode: {PROFILE['leetcode']}")

    path = os.path.join(SAMPLE_DIR, "aniket_mishra_resume.docx")
    try:
        doc.save(path)
        print(f"Created: {path}")
    except PermissionError:
        alt = _fallback_path(path)
        doc.save(alt)
        print(f"Created (fallback): {alt}")


def create_pptx():
    """Create a hiring pitch deck PPTX."""
    from pptx import Presentation

    prs = Presentation()

    # Slide 1: Title
    slide = prs.slides.add_slide(prs.slide_layouts[0])
    slide.shapes.title.text = f"{PROFILE['name']} — Hiring Snapshot"
    slide.placeholders[1].text = f"{PROFILE['current_role']} | {PROFILE['location']}"

    # Slide 2: About
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "About"
    body = slide.placeholders[1]
    body.text = (
        f"{PROFILE['headline']}\n"
        f"Portfolio: {PROFILE['portfolio_site']}\n"
        f"GitHub: {PROFILE['github']}"
    )

    # Slide 3: Experience highlight
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "Experience Highlight"
    body = slide.placeholders[1]
    body.text = (
        f"{PROFILE['current_role']}\n"
        f"{PROFILE['work_highlight']}"
    )

    # Slide 4: Projects
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "Projects (selected)"
    body = slide.placeholders[1]
    lines = []
    for p in PROJECTS[:6]:
        lines.append(f"- {p['name']}: {p['pitch']}")
    body.text = "\n".join(lines)

    # Slide 5: Skills
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "Skills"
    body = slide.placeholders[1]
    body.text = "\n".join([f"- {c}: {n}" for c, n in SKILLS])

    # Slide 6: Contact
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "Contact"
    body = slide.placeholders[1]
    body.text = (
        f"Email: {PROFILE['email']}\n"
        f"LinkedIn: {PROFILE['linkedin']}\n"
        f"GitHub: {PROFILE['github']}\n"
        f"Portfolio: {PROFILE['portfolio_site']}"
    )

    path = os.path.join(SAMPLE_DIR, "aniket_mishra_pitch_deck.pptx")
    try:
        prs.save(path)
        print(f"Created: {path}")
    except PermissionError:
        alt = _fallback_path(path)
        prs.save(alt)
        print(f"Created (fallback): {alt}")


def create_pdf():
    """Create a PDF portfolio snapshot (for PDF ingestion testing)."""
    import fitz  # PyMuPDF

    doc = fitz.open()

    page1 = doc.new_page()
    text1 = "\n".join(
        [
            f"{PROFILE['name']} — Portfolio Snapshot",
            "",
            f"Location: {PROFILE['location']}",
            f"Current: {PROFILE['current_role']}",
            "",
            "Headline:",
            PROFILE["headline"],
            "",
            "Work highlight:",
            PROFILE["work_highlight"],
            "",
            f"Links: {PROFILE['portfolio_site']} | {PROFILE['github']} | {PROFILE['linkedin']}",
            f"Generated: {TODAY}",
        ]
    )
    page1.insert_text((72, 72), text1, fontsize=11)

    page2 = doc.new_page()
    lines = ["Selected projects:"]
    for p in PROJECTS:
        lines.append(f"- {p['name']} ({p['type']}): {p['pitch']}")
        lines.append(f"  Links: {p['links']}")
    page2.insert_text((72, 72), "\n".join(lines), fontsize=11)

    path = os.path.join(SAMPLE_DIR, "aniket_mishra_portfolio.pdf")
    try:
        doc.save(path)
        doc.close()
        print(f"Created: {path}")
    except PermissionError:
        alt = _fallback_path(path)
        doc.save(alt)
        doc.close()
        print(f"Created (fallback): {alt}")


def create_txt():
    """Create a plain-text Q&A profile (for TXT ingestion testing)."""
    content = "\n".join(
        [
            f"{PROFILE['name']} — Hiring FAQ",
            f"Generated: {TODAY}",
            "",
            "Q: Where are you based?",
            f"A: {PROFILE['location']}",
            "",
            "Q: What is your current role?",
            f"A: {PROFILE['current_role']}",
            "",
            "Q: What kinds of roles are you targeting?",
            "A: Backend/full-stack roles focused on AI-powered products, RAG, and agentic systems.",
            "",
            "Q: What is one highlight from your work?",
            f"A: {PROFILE['work_highlight']}",
            "",
            "Q: What projects should a recruiter/hiring manager look at first?",
            "A: ToonShortsAI, FrontPage.ai, Quick Insight, and the fashion-trends extraction project.",
            "",
            "Links:",
            f"- Portfolio: {PROFILE['portfolio_site']}",
            f"- GitHub: {PROFILE['github']}",
            f"- LinkedIn: {PROFILE['linkedin']}",
            f"- LeetCode: {PROFILE['leetcode']}",
            f"- Email: {PROFILE['email']}",
        ]
    )
    path = os.path.join(SAMPLE_DIR, "aniket_mishra_hiring_faq.txt")
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(content + "\n")
        print(f"Created: {path}")
    except PermissionError:
        alt = _fallback_path(path)
        with open(alt, "w", encoding="utf-8") as f:
            f.write(content + "\n")
        print(f"Created (fallback): {alt}")


if __name__ == "__main__":
    print("Creating sample data files...")
    create_xlsx()
    create_docx()
    create_pptx()
    create_pdf()
    create_txt()
    print("Done! Sample files created in data/sample/")
