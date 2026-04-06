# Streamlit Dashboard: Insurance Dataset

Interactive exploration of medical insurance data with AWS Athena integration and local CSV fallback.

## Files included

- `streamlit_insurance_app.py` — main Streamlit application (queries AWS Athena when credentials available, falls back to local `insurance.csv`).
- `insurance.csv` — local dataset for offline/demo use.
- `requirements.txt` — Python dependencies (exact versions).
- `run.sh` — one-command setup and run script.
- `README.md` — this file.

## Quick start

**One command to run on any laptop:**

```bash
bash run.sh
```

Then open **http://localhost:8501** in your browser to view the dashboard.

### Manual run (alternative)

If you prefer to run manually:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run streamlit_insurance_app.py --server.port 8501
```

## What the app does

- **Data loading:** Prefers local `insurance.csv` for reliable offline demo; optionally queries AWS Athena (Glue table `stroke_prediction`) if valid credentials are configured.
- **Interactive charts:** Histograms, scatter plots, boxplots, and categorical breakdowns using Altair.
- **Filters:** Region, smoker status, age range, BMI range via sidebar controls.
- **Export:** Download filtered data as CSV.
- **Security:** No secrets committed; credentials loaded from `~/.streamlit_aws_creds.json` or environment variables (if needed).
.
