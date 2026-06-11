#!/usr/bin/env python3
import os
import re
import json
import smtplib
from email.mime.text import MIMEText
from datetime import datetime, timezone
from urllib.parse import quote_plus, urljoin

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://www.jobs.nhs.uk/candidate/search/results"
JOB_BASE = "https://www.jobs.nhs.uk"
DATA_FILE = "seen_jobs.json"

KEYWORDS = [
    "Triage Nurse",
    "Staff Nurse",
    "Staff Nurse - Registered General Nurse",
    "District Nursing Sister",
    "Charge Nurse",
    "Lung Cancer Screening Nurse",
    "Specialist Nurse",
    "Community Public Health Nurse",
    "School Nursing",
    "Community Staff Nurse",
    "District Nursing Service",
    "Chemotherapy Nurse",
    "Chemotherapy Nurse Trainee",
    "Lunesdale District Nurses",
    "Registered Nurse",
]

CONTRACT_TYPE = "Permanent,Fixed-Term"
PAY_BAND = "BAND_5,BAND_6"
LANGUAGE = "en"


def build_search_url(keyword: str) -> str:
    return (
        f"{BASE_URL}?keyword={quote_plus(keyword)}"
        f"&skipPhraseSuggester=true"
        f"&contractType={quote_plus(CONTRACT_TYPE)}"
        f"&payBand={quote_plus(PAY_BAND)}"
        f"&language={LANGUAGE}"
    )


def load_seen():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f))
    return set()


def save_seen(seen):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(seen), f, ensure_ascii=False, indent=2)


def fetch_jobs_for_keyword(keyword: str):
    url = build_search_url(keyword)
    headers = {"User-Agent": "Mozilla/5.0"}
    r = requests.get(url, headers=headers, timeout=30)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")

    jobs = []
    # Robust-ish extraction: look for result links that likely point to vacancy pages
    for a in soup.select('a[href]'):
        href = a.get('href', '')
        text = ' '.join(a.get_text(' ', strip=True).split())
        if not text:
            continue
        if '/candidate/job/' in href or '/job/' in href:
            job_url = urljoin(JOB_BASE, href)
            jobs.append((text, job_url))

    # De-duplicate by URL/title pair
    uniq = []
    seen_local = set()
    for title, job_url in jobs:
        key = (title, job_url)
        if key not in seen_local:
            seen_local.add(key)
            uniq.append({"title": title, "url": job_url, "keyword": keyword})
    return uniq


def email_results(new_jobs):
    email_user = os.environ.get("EMAIL_USER")
    email_pass = os.environ.get("EMAIL_PASS")
    email_receiver = os.environ.get("EMAIL_RECEIVER")

    if not email_user or not email_pass or not email_receiver:
        print("Email env vars not set; skipping email.")
        return

    subject = f"Daily NHS Nursing Jobs Update - {len(new_jobs)} new"
    body = [f"New jobs found: {len(new_jobs)}", ""]
    for i, job in enumerate(new_jobs, 1):
        body += [
            f"{i}. {job['title']}",
            f"Keyword: {job['keyword']}",
            f"Link: {job['url']}",
            "",
        ]

    msg = MIMEText("\n".join(body), _charset="utf-8")
    msg["Subject"] = subject
    msg["From"] = email_user
    msg["To"] = email_receiver

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(email_user, email_pass)
        server.send_message(msg)


def main():
    seen = load_seen()
    new_jobs = []

    for kw in KEYWORDS:
        try:
            jobs = fetch_jobs_for_keyword(kw)
        except Exception as e:
            print(f"[WARN] {kw}: {e}")
            continue

        for job in jobs:
            dedupe_key = job['url'] or f"{job['title']}|{kw}"
            if dedupe_key not in seen:
                seen.add(dedupe_key)
                new_jobs.append(job)

    save_seen(seen)

    print(f"New jobs found: {len(new_jobs)}")
    for job in new_jobs:
        print(f"- {job['title']} | {job['url']}")

    if new_jobs:
        email_results(new_jobs)


if __name__ == '__main__':
    main()
