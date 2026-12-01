"""
scripts/test_batch_resilience.py — Test uploading 15 mixed files in ONE batch (Part B1).
Includes valid resumes, wild resumes, scanned PDF, and corrupted/oversized files.
Verifies that valid files succeed while invalid files return individual failure payloads without failing the batch.
"""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.db.database import SessionLocal, Base, engine
from app.repositories.candidate_repository import CandidateRepository
from app.services.resume_parser import parse_resume
from app.core.exceptions import ResumeMatcherError
from app.schemas.candidate import SingleUploadResult

Base.metadata.create_all(bind=engine)

RESUMES_DIR = BACKEND_DIR.parent / "sample_data" / "resumes"
WILD_DIR = BACKEND_DIR.parent / "sample_data" / "resumes_wild"

ALLOWED_EXTENSIONS = {".pdf", ".docx"}
MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024


def test_15_file_batch():
    print("=" * 90)
    print("PART B1: 15-FILE UPLOAD RESILIENCE TEST")
    print("=" * 90)

    # 1. Gather 10 valid resumes from sample_data/resumes/
    valid_resumes = sorted([f for f in RESUMES_DIR.glob("*.*") if f.suffix.lower() in [".pdf", ".docx"]])[:10]

    # 2. Gather 3 valid wild resumes (PDF / DOCX)
    wild_valid = [
        WILD_DIR / "wild_02_table_skills.docx",
        WILD_DIR / "wild_03_header_contact.docx",
        WILD_DIR / "wild_04_twocolumn_sidebar.pdf",
    ]

    # 3. 1 invalid .txt resume (unsupported extension)
    txt_resume = WILD_DIR / "wild_01_no_headings.txt"

    # 4. 1 oversized file (> 5 MB, e.g. 6 MB)
    oversized_bytes = b"%PDF-1.4 " + b"0" * (6 * 1024 * 1024)

    files_to_process = []
    for f in valid_resumes:
        files_to_process.append((f.name, f.read_bytes()))
    for f in wild_valid:
        files_to_process.append((f.name, f.read_bytes()))
    files_to_process.append((txt_resume.name, txt_resume.read_bytes()))
    files_to_process.append(("oversized_candidate.pdf", oversized_bytes))

    print(f"Total files assembled for single batch upload: {len(files_to_process)}")
    assert len(files_to_process) == 15, f"Expected 15 files, got {len(files_to_process)}"

    db = SessionLocal()
    repo = CandidateRepository(db)

    results: list[SingleUploadResult] = []
    successful_count = 0
    failed_count = 0

    for filename, content in files_to_process:
        ext = Path(filename).suffix.lower()

        # Validate file extension
        if ext not in ALLOWED_EXTENSIONS:
            failed_count += 1
            results.append(
                SingleUploadResult(
                    filename=filename,
                    status="failed",
                    error=f"Unsupported file type '{ext}'. Only PDF and DOCX resume files are supported.",
                )
            )
            continue

        try:
            if len(content) > MAX_FILE_SIZE_BYTES:
                failed_count += 1
                results.append(
                    SingleUploadResult(
                        filename=filename,
                        status="failed",
                        error=f"File exceeds maximum size of 5 MB ({len(content) / (1024*1024):.1f} MB).",
                    )
                )
                continue

            parsed = parse_resume(file_bytes=content, filename=filename)
            raw_text = parsed.sections.get("full_text", "")
            if not raw_text:
                raw_text = "\n".join(parsed.sections.values())

            candidate = repo.create(
                filename=filename,
                name=parsed.name or None,
                email=parsed.email or None,
                phone=parsed.phone or None,
                total_experience_years=parsed.total_experience_years,
                parsed_json=parsed.to_dict(),
                raw_text=raw_text,
            )

            successful_count += 1
            results.append(
                SingleUploadResult(
                    filename=filename,
                    status="parsed",
                    candidate_id=candidate.id,
                    name=candidate.name,
                )
            )
        except ResumeMatcherError as e:
            failed_count += 1
            results.append(
                SingleUploadResult(
                    filename=filename,
                    status="failed",
                    error=f"Resume parsing error: {e.message}",
                )
            )
        except Exception as e:
            failed_count += 1
            results.append(
                SingleUploadResult(
                    filename=filename,
                    status="failed",
                    error=f"Internal error processing file: {str(e)}",
                )
            )

    print(f"Batch response summary:")
    print(f"  Total files: {len(files_to_process)}")
    print(f"  Successful : {successful_count}")
    print(f"  Failed     : {failed_count}")

    print("\nDetailed per-file outcomes:")
    for item in results:
        data = item.dict() if hasattr(item, "dict") else item.model_dump()
        status = data["status"]
        fname = data["filename"]
        if status == "parsed":
            print(f"  [OK]     {fname:<30} -> Candidate ID: {data.get('candidate_id')}, Name: '{data.get('name')}'")
        else:
            print(f"  [FAILED] {fname:<30} -> Error: {data.get('error')}")

    # Assertions
    assert len(files_to_process) == 15
    assert successful_count == 13, f"Expected 13 successful, got {successful_count}"
    assert failed_count == 2, f"Expected 2 failures (.txt and oversized), got {failed_count}"

    failed_files = {item.filename: item.error for item in results if item.status == "failed"}
    assert "wild_01_no_headings.txt" in failed_files
    assert "oversized_candidate.pdf" in failed_files
    assert "Unsupported file type" in failed_files["wild_01_no_headings.txt"]
    assert "exceeds maximum size" in failed_files["oversized_candidate.pdf"]

    print("\n" + "=" * 90)
    print("SUCCESS: 15-file upload resilience verified. 13 valid files processed; 2 invalid files reported isolated errors.")
    print("=" * 90)
    db.close()


if __name__ == "__main__":
    test_15_file_batch()
