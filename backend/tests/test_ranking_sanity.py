"""
tests/test_ranking_sanity.py — Domain and Ranking Sanity Assertions from Ground Truth.

Ensures that ranking order across all 3 JDs strictly adheres to candidate true domains
and capabilities rather than engine artifacts:
  - AI/ML JD: Rohit Verma and Dr. Kavita Krishnan are the top 2.
  - React JD: Priya Patel, Meera Deshmukh, Sneha Banerjee, and Ananya Iyer are in the top 5
    and rank strictly above all non-frontend candidates (Aravind, Rahul, Siddharth, Vikram, Rohit, Kavita).
  - Java JD: Aravind Sharma, Siddharth Reddy, Vikram Singh, Ananya Iyer, and Sneha Banerjee are in the top 6.
  - Pooja Hegde (off-domain marketer) is strictly last (#12) for all 3 JDs.
"""

import json
from pathlib import Path
import pytest

from app.services.text_extractor import extract_text
from app.services.jd_parser import parse_jd
from app.services.resume_parser import parse_resume
from app.services.embedding_service import get_embedding_service
from app.services.skills_taxonomy import get_taxonomy
from app.services.matching_engine import rank, SCORING

BASE_DIR = Path(__file__).resolve().parent.parent.parent
RESUMES_DIR = BASE_DIR / "sample_data" / "resumes"
JDS_DIR = BASE_DIR / "sample_data" / "jds"
GROUND_TRUTH_FILE = RESUMES_DIR / "ground_truth.json"


@pytest.fixture(scope="module")
def shared_resources():
    taxonomy = get_taxonomy()
    embed_service = get_embedding_service()
    with open(GROUND_TRUTH_FILE, "r", encoding="utf-8") as f:
        ground_truth = json.load(f)

    resume_files = sorted(
        [f for f in RESUMES_DIR.iterdir() if f.suffix.lower() in {".pdf", ".docx"}]
    )
    candidates = [
        parse_resume(f.read_bytes(), f.name, today=(2026, 11))
        for f in resume_files
    ]
    return taxonomy, embed_service, candidates, ground_truth


def test_ground_truth_domain_annotations(shared_resources):
    """Verify ground_truth.json contains domain and suitable_for fields for all candidates."""
    _, _, _, ground_truth = shared_resources
    assert len(ground_truth) == 12
    for filename, data in ground_truth.items():
        assert "domain" in data, f"Missing 'domain' in {filename}"
        assert "suitable_for" in data, f"Missing 'suitable_for' in {filename}"
        assert isinstance(data["suitable_for"], list)


def test_aiml_jd_ranking_sanity(shared_resources):
    """AI/ML JD: Rohit Verma and Dr. Kavita Krishnan must be the top 2 candidates."""
    taxonomy, embed_service, candidates, _ = shared_resources
    jd_path = JDS_DIR / "aiml_engineer_jd.pdf"
    jd_text = extract_text(jd_path.read_bytes(), jd_path.name)
    jd = parse_jd(jd_text)

    ranked = rank(jd, candidates, taxonomy=taxonomy, embed_service=embed_service)
    top_2_names = [cand.name for cand, _ in ranked[:2]]

    assert "ROHIT VERMA" in top_2_names or "Rohit Verma" in top_2_names, f"Rohit Verma not in top 2: {top_2_names}"
    assert any("KAVITA" in n.upper() for n in top_2_names), f"Dr. Kavita Krishnan not in top 2: {top_2_names}"

    # Verify Pooja Hegde is strictly last
    last_cand, last_result = ranked[-1]
    assert "POOJA" in last_cand.name.upper(), f"Pooja Hegde is not last on AI/ML JD: last is {last_cand.name} with score {last_result.final_score}"


def test_react_jd_ranking_sanity(shared_resources):
    """
    React JD: Priya, Meera, Sneha, and Ananya must be in the top 5
    and rank strictly above all non-frontend candidates (Aravind, Rahul, Siddharth, Vikram, Rohit, Kavita).
    """
    taxonomy, embed_service, candidates, _ = shared_resources
    jd_path = JDS_DIR / "react_frontend_jd.docx"
    jd_text = extract_text(jd_path.read_bytes(), jd_path.name)
    jd = parse_jd(jd_text)

    ranked = rank(jd, candidates, taxonomy=taxonomy, embed_service=embed_service)
    ranked_names = [cand.name for cand, _ in ranked]
    top_5_names = ranked_names[:5]

    for expected_name_part in ["Priya", "Meera", "Sneha", "Ananya"]:
        assert any(expected_name_part.upper() in n.upper() for n in top_5_names), (
            f"Expected {expected_name_part} in top 5, but got: {top_5_names}"
        )

    # Find ranks of frontend candidates vs non-frontend candidates
    frontend_ranks = [
        ranked_names.index(n) for n in ranked_names
        if any(p.upper() in n.upper() for p in ["Priya", "Meera", "Sneha", "Ananya"])
    ]
    non_frontend_parts = ["Aravind", "Rahul", "Siddharth", "Vikram", "Rohit", "Kavita"]
    non_frontend_ranks = [
        ranked_names.index(n) for n in ranked_names
        if any(p.upper() in n.upper() for p in non_frontend_parts)
    ]

    assert max(frontend_ranks) < min(non_frontend_ranks), (
        f"Frontend candidates ({frontend_ranks}) did not all outrank non-frontend candidates ({non_frontend_ranks})"
    )

    # Verify Pooja Hegde is strictly last
    last_cand, last_result = ranked[-1]
    assert "POOJA" in last_cand.name.upper(), f"Pooja Hegde is not last on React JD: last is {last_cand.name} with score {last_result.final_score}"


def test_java_jd_ranking_sanity(shared_resources):
    """
    Java JD: Aravind, Siddharth, Vikram, Ananya, and Sneha must be in the top 6.
    Pooja Hegde must be strictly last (#12).
    """
    taxonomy, embed_service, candidates, _ = shared_resources
    jd_path = JDS_DIR / "java_backend_jd.txt"
    jd_text = extract_text(jd_path.read_bytes(), jd_path.name)
    jd = parse_jd(jd_text)

    ranked = rank(jd, candidates, taxonomy=taxonomy, embed_service=embed_service)
    top_6_names = [cand.name for cand, _ in ranked[:6]]

    for expected_name_part in ["Aravind", "Siddharth", "Vikram", "Ananya", "Sneha"]:
        assert any(expected_name_part.upper() in n.upper() for n in top_6_names), (
            f"Expected {expected_name_part} in top 6, but got: {top_6_names}"
        )

    # Verify Pooja Hegde is strictly last
    last_cand, last_result = ranked[-1]
    assert "POOJA" in last_cand.name.upper(), f"Pooja Hegde is not last on Java JD: last is {last_cand.name} with score {last_result.final_score}"


def test_pooja_marketer_last_on_all_jds(shared_resources):
    """Pooja Hegde (marketer) must be strictly last on all 3 sample JDs."""
    taxonomy, embed_service, candidates, _ = shared_resources
    jd_files = ["java_backend_jd.txt", "react_frontend_jd.docx", "aiml_engineer_jd.pdf"]

    for jf in jd_files:
        jd_path = JDS_DIR / jf
        jd_text = extract_text(jd_path.read_bytes(), jd_path.name)
        jd = parse_jd(jd_text)
        ranked = rank(jd, candidates, taxonomy=taxonomy, embed_service=embed_service)

        last_cand, last_result = ranked[-1]
        assert "POOJA" in last_cand.name.upper(), (
            f"Pooja Hegde was not rank #12 on {jf}! Last was {last_cand.name} ({last_result.final_score}%)"
        )
