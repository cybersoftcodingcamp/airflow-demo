import json
from datetime import datetime, timezone

import arxiv
import pandas as pd
from minio import Minio
from minio.error import S3Error
from io import BytesIO


# ====== MinIO config ======
MINIO_ENDPOINT = "localhost:9000"
MINIO_ACCESS_KEY = "minioadmin"
MINIO_SECRET_KEY = "minioadmin123"
MINIO_BUCKET = "arxiv"
MINIO_SECURE = False  # local http

client = Minio(
    MINIO_ENDPOINT,
    access_key=MINIO_ACCESS_KEY,
    secret_key=MINIO_SECRET_KEY,
    secure=MINIO_SECURE,
)


def ensure_bucket(bucket: str):
    if not client.bucket_exists(bucket):
        client.make_bucket(bucket)


def put_json(bucket: str, object_name: str, data):
    payload = json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")
    client.put_object(
        bucket_name=bucket,
        object_name=object_name,
        data=BytesIO(payload),
        length=len(payload),
        content_type="application/json",
    )


def scrape_arxiv(query: str, max_results: int = 20):
    search = arxiv.Search(
        query=query,
        max_results=max_results,
        sort_by=arxiv.SortCriterion.SubmittedDate,
    )

    papers = []
    for r in arxiv.Client().results(search):
        paper = {
            "id": r.get_short_id(),  # giống arXiv id
            "title": (r.title or "").strip(),
            "authors": [a.name for a in (r.authors or [])],
            "abstract": (r.summary or "").strip(),
            "published": r.published.date().isoformat() if r.published else None,
            "updated": r.updated.date().isoformat() if r.updated else None,
            "categories": list(r.categories or []),
            "pdf_url": r.pdf_url,
            "doi": r.doi,
            "comment": r.comment,
            "journal_ref": r.journal_ref,
            "scraped_at": datetime.now(timezone.utc).isoformat(),
        }
        papers.append(paper)

    return papers


def clean_papers(papers):
    df = pd.DataFrame(papers)

    # 1) loại paper thiếu field critical
    critical_fields = ["id", "title"]
    before = len(df)
    df = df.dropna(subset=critical_fields)
    # title trống cũng coi như lỗi
    df = df[df["title"].astype(str).str.strip() != ""]
    removed = before - len(df)

    # 2) add data quality flag
    df["data_quality"] = "good"
    if "abstract" in df.columns:
        missing_abs = df["abstract"].isna() | (df["abstract"].astype(str).str.strip() == "")
        df.loc[missing_abs, "data_quality"] = "missing_abstract"

    cleaned = df.to_dict(orient="records")

    stats = {
        "original_count": before,
        "cleaned_count": len(cleaned),
        "removed_count": removed,
        "missing_abstract_count": int((df["data_quality"] == "missing_abstract").sum()) if len(df) else 0,
    }
    return cleaned, stats


def main():
    ensure_bucket(MINIO_BUCKET)

    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    # ---- Step A: Scrape ----
    papers = scrape_arxiv(query="cat:cs.AI AND LLM", max_results=30)

    raw_path = f"{run_id}/scrape_arxiv_papers.json"
    put_json(MINIO_BUCKET, raw_path, papers)
    print(f"[OK] Saved raw: s3://{MINIO_BUCKET}/{raw_path} ({len(papers)} papers)")

    # ---- Step B: Clean ----
    cleaned, stats = clean_papers(papers)

    clean_path = f"{run_id}/clean_data.json"
    put_json(MINIO_BUCKET, clean_path, cleaned)
    print(f"[OK] Saved clean: s3://{MINIO_BUCKET}/{clean_path} ({len(cleaned)} papers)")
    print("[STATS]", stats)


if __name__ == "__main__":
    try:
        main()
    except S3Error as e:
        print("MinIO error:", e)
