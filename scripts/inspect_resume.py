#!/usr/bin/env python3
"""
scripts/inspect_resume.py — CLI tool to inspect parsed output of any resume (PDF or DOCX).

Usage:
    python scripts/inspect_resume.py <path_to_resume_file>

Prints:
    - Parsed text length & preview
    - Detected resume sections
    - Parsed contact details (Name, Email, Phone, LinkedIn, Location)
    - Parsed experience entries (Title, Company, Dates, Years, Skills detected)
    - Calculated total experience years
    - Parsed education (Degree, Level, Field, Institution, Year)
    - Parsed skills grouped by section
    - Any parser warnings emitted
"""

import sys
from pathlib import Path

# Add backend to sys.path
BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.services.text_extractor import extract_text
from app.services.resume_parser import parse_resume


def inspect(file_path_str: str) -> None:
    path = Path(file_path_str)
    if not path.exists():
        print(f"Error: File '{file_path_str}' does not exist.", file=sys.stderr)
        sys.exit(1)

    file_bytes = path.read_bytes()
    filename = path.name

    print("=" * 80)
    print(f"INSPECTING RESUME: {filename}")
    print("=" * 80)

    # 1. Text extraction & length
    try:
        raw_text = extract_text(file_bytes, filename)
    except Exception as exc:
        print(f"Text Extraction Failed: {exc}", file=sys.stderr)
        sys.exit(1)

    print(f"\n[1] TEXT EXTRACTION:")
    print(f"  Raw character length: {len(raw_text):,} characters")
    print(f"  Line count:           {len(raw_text.splitlines()):,} lines")
    print("  Preview (first 5 lines):")
    for i, line in enumerate(raw_text.splitlines()[:5], 1):
        if line.strip():
            print(f"    {i}. {line.strip()}")

    # 2. Parse resume
    parsed = parse_resume(file_bytes, filename, today=(2026, 11))

    # 3. Detected Sections
    print(f"\n[2] DETECTED SECTIONS:")
    if parsed.sections:
        for sname, stext in parsed.sections.items():
            print(f"  • {sname.upper():<16} ({len(stext)} chars, {len(stext.splitlines())} lines)")
    else:
        print("  (No discrete section headings detected; parsed as free-form document)")

    # 4. Contact Information
    print(f"\n[3] CONTACT INFORMATION:")
    print(f"  Name:       {parsed.name or 'N/A'}")
    print(f"  Email:      {parsed.email or 'N/A'}")
    print(f"  Phone:      {parsed.phone or 'N/A'}")
    print(f"  LinkedIn:   {parsed.linkedin_url or 'N/A'}")
    print(f"  GitHub:     {parsed.github_url or 'N/A'}")
    print(f"  Location:   {parsed.location or 'N/A'}")

    # 5. Experience
    print(f"\n[4] EXPERIENCE ENTRIES:")
    print(f"  Calculated Total Experience: {parsed.total_experience_years:.1f} years")
    if parsed.experience_entries:
        for idx, exp in enumerate(parsed.experience_entries, 1):
            dates_str = f"{exp.start_date or 'N/A'} - {exp.end_date or 'N/A'}"
            print(f"  [{idx}] {exp.title or 'Unknown Title'} at {exp.company or 'Unknown Company'}")
            years_str = f"{(exp.months / 12.0):.1f} years ({exp.months} mos)"
            print(f"      Dates: {dates_str} [{years_str}]")
            if exp.skills_in_entry:
                print(f"      Skills in entry: {', '.join(exp.skills_in_entry)}")
            if exp.description:
                desc_first = exp.description.splitlines()[0][:90]
                print(f"      Summary: {desc_first}...")
    else:
        print("  (No structured experience entries parsed)")

    # 6. Education
    print(f"\n[5] EDUCATION:")
    if parsed.education:
        for idx, edu in enumerate(parsed.education, 1):
            deg = edu.degree or "Degree"
            lvl = f"[{edu.level.upper()}]" if edu.level else ""
            fld = f"in {edu.field}" if edu.field else ""
            inst = f"@ {edu.institution}" if edu.institution else ""
            yr = f"({edu.year})" if edu.year else ""
            print(f"  [{idx}] {deg} {lvl} {fld} {inst} {yr}".strip())
    else:
        print("  (No education entries detected)")

    # 7. Skills by Section
    print(f"\n[6] PARSED SKILLS BY SECTION ({len(parsed.skills)} total skills):")
    skills_by_section: dict[str, list[str]] = {}
    for s in parsed.skills:
        sec = s.section or "unassigned"
        skills_by_section.setdefault(sec, []).append(f"{s.name} ({s.confidence})")

    for sec, skills in skills_by_section.items():
        print(f"  Section '{sec}' ({len(skills)} skills):")
        print(f"    {', '.join(skills)}")

    # 8. Parser Warnings
    print(f"\n[7] PARSER WARNINGS / ANOMALIES:")
    if parsed.parse_warnings:
        for w in parsed.parse_warnings:
            print(f"  ⚠️  {w}")
    else:
        print("  ✓ Zero warnings emitted. Clean parse.")

    print("\n" + "=" * 80)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scripts/inspect_resume.py <path_to_resume_file>")
        sys.exit(1)
    inspect(sys.argv[1])
