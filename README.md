# FinXplore

> **Upload your money data. See your financial health clearly.**

FinXplore is a full-stack personal finance analytics web app, and the **successor (v2) of Project 1, the [Personal Finance Analytics System](YOUR-PROJECT-1-REPO-URL)**. Project 1 was a Python analytics engine that ran on static CSV files and notebooks. FinXplore turns that engine into a multi-user web application with sign-in, a cloud database and interactive dashboards.

**Live demo:** [YOUR-RENDER-APP-URL](YOUR-RENDER-APP-URL) (on Render's free plan, the first load after a quiet period can take about a minute)

---

## Index

| # | Section | What you will find |
|--:|---------|--------------------|
| 1 | [Project Overview](#project-overview) | The problem and the solution |
| 2 | [Key Features](#key-features) | What the app does |
| 3 | [Tech Stack](#tech-stack) | Tools and why they are used |
| 4 | [Skills Demonstrated](#skills-demonstrated) | What this project shows about my work |
| 5 | [From v1 to v2](#from-v1-to-v2) | How the project has grown |
| 6 | [System Architecture](#system-architecture) | How the pieces connect |
| 7 | [Security and Data Handling](#security-and-data-handling) | How user data is protected |
| 8 | [Financial Logic](#financial-logic) | Formulas and the Wealth Score |
| 9 | [Project Structure](#project-structure) | Where everything lives |
| 10 | [Run Locally](#run-locally) | Setup steps |
| 11 | [Deploy on Render](#deploy-on-render) | Hosting steps |
| 12 | [Roadmap and Limitations](#roadmap-and-limitations) | What is next |
| 13 | [Connect With Me](#connect-with-me) | Profile links |

---

## Project Overview

Income, expenses, assets and loans usually sit in separate places, so it is hard to answer a simple question: *"How healthy are my finances?"*

FinXplore lets a user upload that data as CSV files. It validates and cleans each file, stores it in a cloud database, and presents it as charts, status indicators and a 100-point **Wealth Score** that can be traced back to clear rules.

---

## Key Features

- **Authentication:** email and password sign-up with email confirmation, plus Google sign-in, using Supabase Auth.
- **Guided onboarding:** one step at a time (name, income, expenses, assets, loans) with a progress bar and sample CSVs.
- **Automated data cleaning:** column names, missing values, currency symbols, mixed date formats and duplicates.
- **Upload validation:** required columns, allowed values, non-negative amounts, 2 MB and 5,000-row limits.
- **Analysis dashboards:** Income, Expense, Assets and Loans pages with summary cards and animated Chart.js charts.
- **Explainable numbers:** info pop-ups on the analysis cards show the formula with the user's own values.
- **Wealth Scores:** key figures, red/yellow/green indicators and an overall score meter.
- **Data management:** view, edit or replace any table from the side menu, with the same checks as onboarding.
- **AI Chat (interface only):** the chat screen is built; the assistant is not connected yet.

---

## Tech Stack

| Layer | Technology | Purpose |
|-------|------------|---------|
| Backend | Python, Flask | Page routes, JSON APIs, sessions |
| Data processing | pandas | Cleaning, validation, aggregation, KPIs |
| Database | Supabase (PostgreSQL) | Per-user financial data and profiles |
| Authentication | Supabase Auth, Google OAuth | Sign-up and login |
| Frontend | HTML, CSS, JavaScript, Jinja2 | Pages and interactions |
| Visualisation | Chart.js | Interactive charts |
| Hosting | Render, Gunicorn | Production deployment |
| Version control | Git, GitHub | Source and history |

---

## Skills Demonstrated

- **Data analysis:** turning financial questions into measurable KPIs (savings rate, EMI burden, debt-to-asset ratio, net worth, concentration).
- **Data engineering:** a validation and cleaning pipeline for messy user uploads.
- **Backend development:** REST-style endpoints, session handling and route protection.
- **Database integration:** user-scoped queries, paginated reads and all-or-nothing table replacement.
- **Software design:** reuse of the v1 calculation modules instead of rewriting the logic in the web layer.
- **Product thinking:** onboarding, clear error messages and explainable results.

---

## From v1 to v2

| Area | v1: Personal Finance Analytics System | v2: FinXplore |
|------|--------------------------------------|---------------|
| Interface | Python functions and Jupyter notebooks | Web application |
| Users | Single dataset | Multiple users with login |
| Storage | Static CSV files | Supabase database |
| Data input | Files in a folder | Upload and edit in the browser |
| Charts | Matplotlib | Interactive Chart.js |
| Health score | Rule-based, 100 points | Same model, shown as a visual meter |

---

## System Architecture

```text
   Browser (HTML / CSS / JavaScript / Chart.js)
        |                              |
        | sign up / log in             | pages, CSV uploads, JSON
        v                              v
   Supabase Auth  -- token -->   Flask app (main.py)
                                       |
                      +----------------+----------------+
                      v                                 v
              src/ingest.py                  src/analysis_report.py
              validate and clean             build cards and charts
                      |                                 |
              src/data_cleaning.py           src/analytics.py
                      |                      src/financial_metrics.py
                      v                                 ^
                 Supabase database  --------------------+
```

**Design principle:** `Upload -> Validate -> Clean -> Store -> Calculate -> Visualise`

---

## Security and Data Handling

- The Supabase access token is verified on the server before a Flask session starts.
- The secret key is used only on the server and is never sent to the browser.
- Data queries are filtered by the user ID held in the server session, not one sent by the browser.
- Session cookies are `HttpOnly` with `SameSite=Lax`.
- Secrets are read from environment variables, and `.env` is excluded from Git.

---

## Financial Logic

| Metric | Formula |
|--------|---------|
| Monthly expense | Daily x 30 + Weekly x 4.33 + Monthly x 1 |
| Monthly cash flow | Income - Monthly expenses - EMI |
| Savings rate | Cash flow / Income x 100 |
| EMI burden | EMI / Income x 100 |
| Debt-to-asset ratio | Total debt / Total assets x 100 |
| Net worth | Total assets - Total debt |

### Wealth Score (100 points)

| Component | Maximum | Points by status |
|-----------|--------:|------------------|
| Savings health | 40 | Excellent 40, Good 30, Needs Improvement 20, Poor 10 |
| Debt position | 40 | No Debt 40, Low 30, Moderate 20, High 10, Very High 5 |
| Net worth | 20 | Positive 20, Neutral 10, Negative 5 |

| Score | 80-100 | 60-79 | 40-59 | 20-39 | 0-19 |
|-------|--------|-------|-------|-------|------|
| Status | Excellent | Good | Needs improvement | Poor | Critical |

The score is rule-based and is **not professional financial advice**.

---

## Project Structure

```text
FinXplore/
├── main.py                  # Flask app: routes, auth, APIs
├── requirements.txt
├── README.md
├── src/
│   ├── ingest.py            # CSV validation and cleaning flow
│   ├── data_cleaning.py     # Cleaning pipeline (from v1)
│   ├── financial_metrics.py # Calculations (from v1)
│   ├── analytics.py         # Interpretation and scoring (from v1)
│   └── analysis_report.py   # Data for dashboard pages
├── templates/               # Jinja2 HTML pages
├── static/
│   ├── style.css            # Shared theme
│   ├── js/                  # Page scripts
│   └── images/              # Logo, icons, background
└── data/                    # Sample CSV files
```

---

## Run Locally

**You need:** Python 3.13 and a Supabase project.

```bash
git clone YOUR-REPO-URL
cd YOUR-REPO-FOLDER
python -m venv venv
venv\Scripts\activate          # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
python main.py
```

Before running, create a `.env` file in the project root:

```env
SUPABASE_URL=your-project-url
SUPABASE_KEY=your-publishable-key
SUPABASE_SECRET_KEY=your-secret-key
FLASK_SECRET_KEY=a-long-random-string
```

Open `http://127.0.0.1:5000`. Sample files to upload are in `data/`.

**Database setup:** the app expects the tables `profiles`, `income`, `expenses`, `assets` and `liabilities`, and a database function `replace_user_rows`. Their SQL is not yet included in this repository.

---

## Deploy on Render

1. Push the project to GitHub.
2. In Render, create a **New Web Service** and connect the repository.
3. Use these settings:

| Setting | Value |
|---------|-------|
| Runtime | Python 3 |
| Build command | `pip install -r requirements.txt` |
| Start command | `gunicorn main:app` |

4. Add the environment variables `SUPABASE_URL`, `SUPABASE_KEY`, `SUPABASE_SECRET_KEY`, `FLASK_SECRET_KEY` and `PYTHON_VERSION=3.13.5`.
5. In Supabase, open **Authentication > URL Configuration**. Set the Site URL to your Render address and add `https://YOUR-APP.onrender.com/login` to the redirect URLs.

---

## Roadmap and Limitations

| Upgrade | Status |
|---------|--------|
| Database integration | Done |
| Interactive frontend and dashboards | Done |
| ML predictions (for example, expense forecasting) | Planned |
| RAG-based financial chatbot | Planned |

**Current limitations**

- Monthly expense values are estimates based on fixed frequency multipliers.
- Uploading a CSV replaces that table; it does not add to it.
- Files must follow the expected column names.
- AI Chat does not answer questions yet.

---

## Connect With Me

**Harshad Thakur** | Data Science / Analytics

| Platform | Link |
|----------|------|
| LinkedIn | [YOUR-LINKEDIN-URL](YOUR-LINKEDIN-URL) |
| GitHub | [YOUR-GITHUB-URL](YOUR-GITHUB-URL) |
| Portfolio | [YOUR-PORTFOLIO-URL](YOUR-PORTFOLIO-URL) |
| Email | YOUR-EMAIL |
