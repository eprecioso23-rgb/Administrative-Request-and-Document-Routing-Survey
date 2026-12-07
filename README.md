# ADSSU Administrative Request and Document Routing Dashboard

An interactive data mining dashboard (Streamlit) that analyzes the **ADSSU
Administrative Request and Document Routing Survey** to show where student
requests slow down, which offices and steps are involved, and what is associated
with a smooth or failed request.

**Capstone 1** | **Author:** _Your Name_ | **Adviser:** _Adviser's Name_ | **Year:** 2026

---

## 1. Project overview

Students request documents such as certificates, clearances, and transcripts from
several ADSSU offices. Requests are often passed between offices, and students are
not always told what is happening. This project analyzes survey responses to
understand the current routing process and to provide evidence for a better
document routing and tracking system.

### Objectives
1. Describe how students submit requests and which offices handle them.
2. Measure delays: processing time, wait for first response, and main causes.
3. Examine how referrals and multi-office routing relate to delays and satisfaction.
4. Compare offices, services, colleges, and year levels.
5. Discover patterns (association rules) and key factors (decision tree) linked to
   smooth, delayed, or uncompleted requests.
6. Group requests into experience profiles with clustering.

## 2. Dataset

| Item | Detail |
|---|---|
| Source | Google Forms export (`.xlsx`) |
| Collection date | 7 December 2026 |
| Responses | 31 total; **27 analyzed** (ADSSU students who have requested a service) |
| Questions | 23 (see [docs/DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md)) |
| Personal data | None collected (no names or emails in the export) |

Four responses are excluded by default because the respondent said they are not
an ADSSU student or had never requested a service, yet still answered the
request questions. You can include them with the sidebar checkbox.

> **Limitation:** 27 analyzed responses is a small sample. Everything here is
> descriptive and preliminary; the dashboard warns when fewer than 30 responses
> are analyzed.

## 3. Features

| Tab | What it shows | Technique |
|---|---|---|
| Overview | KPIs, experience, status, services, offices, submission methods | Descriptive statistics |
| Routing flow | Sankey diagram of how requests move; effect of referrals and multi-office routing | Flow analysis, group comparison |
| Delays & challenges | Processing time, first-response wait, delay reasons, challenges, updates | Frequency analysis |
| Offices & services | Side-by-side metrics by office, service, college, year, submission method | Group summaries |
| Association rules | "If A then B" patterns with support, confidence, lift | Association rule mining |
| Prediction | Small decision tree and factor importance | Decision tree (cross-validated) |
| Clusters | Experience profiles of requests | K-Means + PCA |
| Data & export | Cleaned table and CSV download | Preprocessing |

## 4. Preliminary findings (27 analyzed responses)

- Average **ease of process 3.11** and **staff helpfulness 3.11** out of 5.
- Only **37%** described the experience as smooth; 41% said delayed and 22% difficult.
- **48%** of requests were completed; the rest were pending, not completed, or rejected.
- **Registrar's Office** handled 16 of 27 requests (59%).
- **39%** of those who knew were referred to another office; 33% visited two or more offices.
- Most common challenges: **long waiting time (26%)**, being referred to multiple offices (22%), and lack of updates, missing documents, or difficulty contacting the office (19% each).
- Most common delay reason: **staff or office availability**.
- **First-response wait stands out:** all 9 respondents who waited more than 3 days for a first response had a request that was not completed, compared with 28% (5 of 18) of the others. It is also the strongest factor in the decision tree.

Caution: "still pending" requests may simply be recent, and the sample is small.
Re-check these figures in the dashboard when more responses arrive.

## 5. Project structure

```
document-routing/
├── dashboard.py           # Streamlit user interface
├── mining.py              # Cleaning and data mining functions
├── requirements.txt
├── README.md
├── .gitignore
├── data/
│   └── README.md          # Where to put the survey file
└── docs/
    ├── DATA_DICTIONARY.md
    └── USER_GUIDE.md
```

## 6. Installation

```bash
git clone https://github.com/<your-username>/<your-repo>.git
cd <your-repo>

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt
```

## 7. Usage

```bash
streamlit run dashboard.py
```

Open http://localhost:8501, then upload the survey in the sidebar or save it as
`data/survey_responses.xlsx`. See [docs/USER_GUIDE.md](docs/USER_GUIDE.md).

**Deploying:** on Streamlit Community Cloud use main file path `dashboard.py`
(or `document-routing/dashboard.py` if this folder is inside a larger repository).
Raw data is not committed, so upload the file in the app after deployment.

## 8. Methodology

1. **Collection:** Google Form with multiple choice, ordered scales, 1-5 ratings, and multi-select items.
2. **Preprocessing** (`mining.clean_survey`): shorten headers, trim text, standardize college names, convert ordered answers to levels (for example Same day = 0 ... More than 2 weeks = 4), create yes/no flags ("Not sure" is left blank), and compute a *Service quality index* (mean of ease and helpfulness).
3. **Validation:** keep ADSSU students who have requested a service.
4. **Descriptive analysis and group comparison** by office, service, college, year level, and submission method.
5. **Association rules:** one-to-one rules over yes/no facts, ranked by lift, with support and confidence thresholds set in the dashboard.
6. **Decision tree:** depth-limited tree predicting smooth experience, delays, or non-completion from process factors, evaluated with cross-validation against a majority-class baseline.
7. **Clustering:** standardized ratings and process levels, K-Means (k = 2-5), PCA view, silhouette score.

## 9. Assumptions and limitations

- Respondents who wrote "Bachelor of Science in Information System" as their college are mapped to **CCIS**. Change `COLLEGE_FIXES` in `mining.py` if this is wrong.
- "Experienced delays" counts both "Yes" and "Sometimes".
- Each respondent reported on one request; several offices and services have very few responses.
- Self-reported data from one day of collection; correlations do not show cause.
- Future work: more responses, tracking real request timestamps, and testing a document routing prototype against these baseline measures.

## 10. License

For academic use. Add a license (for example MIT) if you plan to share the code.
