import sys
import json
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.services.text_extractor import extract_text
from app.services.jd_parser import parse_jd
from app.services.resume_parser import parse_resume
from app.services.embedding_service import get_embedding_service
from app.services.skills_taxonomy import get_taxonomy
from app.services.matching_engine import match, SCORING

JDS_DIR = BACKEND_DIR.parent / "sample_data" / "jds"
RESUMES_DIR = BACKEND_DIR.parent / "sample_data" / "resumes"

def load_jd(filename):
    p = JDS_DIR / filename
    text = extract_text(p.read_bytes(), p.name)
    return parse_jd(text)

def load_resume(filename):
    p = RESUMES_DIR / filename
    return parse_resume(p.read_bytes(), p.name)

def debug_candidate(cand_filename, jd_filename, cand_label, jd_label):
    jd = load_jd(jd_filename)
    cand = load_resume(cand_filename)
    emb = get_embedding_service()
    tax = get_taxonomy()
    result = match(jd, cand, tax, emb, SCORING)

    print("=" * 80)
    print(f"DEBUG: {cand_label} ({cand.name}) on {jd_label} ({jd.title})")
    print("=" * 80)
    print("\n1. PARSED SKILLS (name + section):")
    for s in cand.skills:
        print(f"   - {s.name} (section: {s.section}, confidence: {s.confidence})")

    print("\n2. MATCHED REQUIRED & PREFERRED SKILLS:")
    print("   Required skills matched:")
    for sm in result.skills_matched:
        if sm.is_required:
            print(f"   [REQ] {sm.jd_skill} -> {sm.candidate_skill} ({sm.match_type}, credit: {sm.credit})")
    print("   Preferred skills matched:")
    for sm in result.skills_matched:
        if not sm.is_required:
            print(f"   [PREF] {sm.jd_skill} -> {sm.candidate_skill} ({sm.match_type}, credit: {sm.credit})")
    print("   Skills missing:")
    for m in result.skills_missing:
        print(f"   [MISSING] {m.skill_name} ({'Required' if m.is_required else 'Preferred'})")

    print("\n3. EXPERIENCE ENTRIES (title, dates, skills_in_entry, relevant?, reason):")
    for e in cand.experience_entries:
        print(f"   Entry: {e.title} at {e.company} ({e.start_date or 'N/A'} - {e.end_date or 'N/A'}, {e.years:.1f}y)")
        print(f"     Skills in entry: {e.skills_detected}")
        # Check relevance
        rel_entry = next((re for re in result.experience_details.entries if re.company == e.company and re.title == e.title), None)
        if rel_entry:
            print(f"     Relevant: {rel_entry.is_relevant} | Reason: {rel_entry.relevance_reason}")
        else:
            print("     (No relevance detail entry found)")

    print(f"\n4. EXPERIENCE YEARS & JD REQUIREMENTS:")
    print(f"   Total Years: {cand.total_experience_years:.1f}y")
    print(f"   Relevant Years: {result.experience_details.relevant_years:.1f}y")
    print(f"   JD Experience: min={jd.min_experience_years}y, max={jd.max_experience_years}y")

    print(f"\n5. COMPONENT SCORES:")
    print(f"   Skill Score:         {result.skill_score:.1f}")
    print(f"   Semantic Score:      {result.semantic_score:.1f}")
    print(f"   Experience Score:    {result.experience_score:.1f}")
    print(f"   Qualification Score: {result.qualification_score:.1f}")
    print(f"   Title Score:         {result.title_relevance_score:.1f}")
    print(f"   TOTAL FINAL SCORE:   {result.final_score:.1f} ({result.band})")
    print()

if __name__ == "__main__":
    debug_candidate("candidate_03_rohit_verma_aiml.pdf", "aiml_engineer_jd.pdf", "Rohit Verma", "AI/ML JD")
    debug_candidate("candidate_03_rohit_verma_aiml.pdf", "react_frontend_jd.docx", "Rohit Verma", "React JD")
    debug_candidate("candidate_12_sneha_banerjee_react_java.pdf", "react_frontend_jd.docx", "Sneha Banerjee", "React JD")
    debug_candidate("candidate_04_ananya_iyer_fullstack.docx", "react_frontend_jd.docx", "Ananya Iyer", "React JD")
