import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.services.text_extractor import extract_text
from app.services.jd_parser import parse_jd
from app.services.resume_parser import parse_resume
from app.services.embedding_service import get_embedding_service, calibrate_cosine
from app.services.matching_engine import normalize_title, SCORING

JDS_DIR = BACKEND_DIR.parent / "sample_data" / "jds"
RESUMES_DIR = BACKEND_DIR.parent / "sample_data" / "resumes"

JD_SPECS = [
    ("java", "java_backend_jd.txt"),
    ("react", "react_frontend_jd.docx"),
    ("aiml", "aiml_engineer_jd.pdf"),
]

def analyze_titles():
    emb = get_embedding_service()
    
    # Load resumes
    resume_files = sorted([f for f in RESUMES_DIR.iterdir() if f.suffix.lower() in {".pdf", ".docx"}])
    candidates = [parse_resume(rf.read_bytes(), rf.name, today=(2026, 11)) for rf in resume_files]

    for jd_key, jd_filename in JD_SPECS:
        jd_path = JDS_DIR / jd_filename
        jd_text = extract_text(jd_path.read_bytes(), jd_filename)
        jd = parse_jd(jd_text)

        jd_raw_title = jd.title or "Software Professional"
        jd_norm_title = normalize_title(jd_raw_title, SCORING.seniority_tokens)
        jd_emb = emb.embed_single(jd_norm_title)

        print("\n" + "=" * 100)
        print(f"JD: {jd_raw_title} (Normalized: '{jd_norm_title}')")
        print("=" * 100)
        print(f"{'Candidate':<20} | {'Best Cand Title':<30} | {'Norm Cand Title':<25} | {'Raw Cos':<8} | {'Calibrated'}")
        print("-" * 100)

        for cand in candidates:
            if cand.job_titles:
                cand_norm_titles = [normalize_title(t, SCORING.seniority_tokens) for t in cand.job_titles]
                title_embs = emb.embed(cand_norm_titles)
                sims = [emb.cosine_similarity(jd_emb, t) for t in title_embs]
                best_idx = int(max(range(len(sims)), key=lambda i: sims[i]))
                best_raw_title = cand.job_titles[best_idx]
                best_norm_title = cand_norm_titles[best_idx]
                best_sim = float(sims[best_idx])
            else:
                best_raw_title = cand.summary[:30] if cand.summary else "N/A"
                best_norm_title = normalize_title(best_raw_title, SCORING.seniority_tokens)
                best_emb = emb.embed_single(best_norm_title)
                best_sim = float(emb.cosine_similarity(jd_emb, best_emb))

            cal = calibrate_cosine(best_sim, SCORING.title_raw_cos_low, SCORING.title_raw_cos_high)
            cal_score = round(max(0.0, min(100.0, cal)), 1)
            print(f"{cand.name:<20} | {best_raw_title:<30} | {best_norm_title:<25} | {best_sim:<8.4f} | {cal_score:.1f}")

if __name__ == "__main__":
    analyze_titles()
