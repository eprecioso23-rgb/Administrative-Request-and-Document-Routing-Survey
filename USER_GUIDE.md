# User Guide

## 1. Start the dashboard

```bash
pip install -r requirements.txt
streamlit run dashboard.py
```

## 2. Load the data

- **Upload:** use *Upload survey export* in the sidebar (`.xlsx` or `.csv` from Google Forms).
- **Automatic:** save the file as `data/survey_responses.xlsx` and restart the app.

The checkbox *Only ADSSU students who have requested a service* removes respondents
who are not students or have never requested a service. Keep it on for analysis.

## 3. Filter

Sidebar filters (college, year level, office, service, submission method) apply to
every tab and KPI. Small groups give unstable results, so check the response count.

## 4. Read the tabs

| Tab | How to use it |
|---|---|
| **Overview** | Start here: experience, status, services, offices, and how requests were submitted. |
| **Routing flow** | Choose stages (for example Office, Referred, Request status). Thicker bands mean more requests. The tables below compare ease, helpfulness, and speed when a request was referred or involved several offices. |
| **Delays & challenges** | Where time is lost: processing time, first-response wait, delay reasons, challenges, status updates, and clarity of requirements. |
| **Offices & services** | Pick a grouping to compare ease, helpfulness, % delayed, % referred, % not completed, and % smooth. Ignore groups with fewer than 5 responses. |
| **Association rules** | Rules like "If first response took over 3 days, then request not completed". Use *lift* above 1 and enough *cases*. Lower support to see more rules. |
| **Prediction** | A small decision tree. Compare *cross-validated accuracy* with the *baseline*. If the tree does not beat the baseline, the factors are not reliable predictors in this sample. |
| **Clusters** | Choose the number of clusters and read the average values per cluster to describe each profile (for example "fast and clear" vs "slow, many offices"). Silhouette under 0.25 means weak separation. |
| **Data & export** | The cleaned table; download as CSV. |

## 5. Reading results responsibly

- Fewer than 30 analyzed responses triggers a warning; treat findings as preliminary.
- Association and importance do not prove cause.
- "Still pending" can mean recent, not stuck.

## 6. Updating with new responses

Download a fresh export from Google Forms and upload it (or replace
`data/survey_responses.xlsx`). All charts update automatically.

## 7. Troubleshooting

| Problem | Fix |
|---|---|
| `ModuleNotFoundError` | Run `pip install -r requirements.txt` in your virtual environment |
| A chart is missing or empty | The question wording changed; add its keyword to `COLUMN_MAP` in `mining.py` |
| "Upload the Google Forms export" message | No file loaded; upload one or place it in `data/` |
| College shows unexpected labels | Adjust `COLLEGE_FIXES` in `mining.py` |
