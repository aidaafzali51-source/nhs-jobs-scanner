# NHS Nursing Job Scanner

Daily scanner for NHS Jobs filtered by nursing keywords, Band 5/6, Permanent/Fixed-Term.

## Files
- `main.py` — scanner and email sender
- `seen_jobs.json` — created automatically to avoid duplicates
- `.github/workflows/daily_scan.yml` — GitHub Actions schedule

## Setup
1. Create a GitHub repo and upload files.
2. Add repository secrets:
   - `EMAIL_USER`
   - `EMAIL_PASS` (Gmail App Password)
   - `EMAIL_RECEIVER`
3. Run manually with:
   ```bash
   python main.py
   ```
4. Scheduled run is daily at 09:30 Iran time (~06:00 UTC).
