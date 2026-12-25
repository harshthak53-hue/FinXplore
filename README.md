# FinXplore

> **Unleash Your Financial Journey!**

FinXplore is a full-stack personal finance analytics web app, and the **successor (v2) of Project 1, the [Personal Finance Analytics System](https://github.com/harshthak53-hue/Personal_Finance_Analytics_System)**. Project 1 was a Python analytics engine that ran on static CSV files and notebooks. FinXplore turns that engine into a multi-user web application with sign-in, a cloud database and interactive dashboards.

**Live demo:** [finxplore.onrender.com](https://finxplore.onrender.com)

> **Note:** The app runs on Render's free plan, so the first load after a quiet period can take 1-2 minutes. Please wait for the server to respond.

---

## Index

| # | Section | What you will find |
|--:|---------|--------------------|
| 1 | [Project Overview](#project-overview) | The problem and the solution |
| 2 | [Key Features](#key-features) | What the app does |
| 3 | [Tech Stack](#tech-stack) | Tools and why they are used |
| 4 | [Skills Demonstrated](#skills-demonstrated) | What this project shows about my work |
| 5 | [Upgrade From v1 to v2](#upgrade-from-v1-to-v2) | How the project has grown |
| 6 | [System Architecture](#system-architecture) | How the pieces connect |
| 7 | [Database Schema](#database-schema) | Tables and access rules |
| 8 | [Security and Data Handling](#security-and-data-handling) | How user data is protected |
| 9 | [Financial Logic](#financial-logic) | Formulas and the Wealth Score |
| 10 | [Project Structure](#project-structure) | Where everything lives |
| 11 | [Roadmap and Limitations](#roadmap-and-limitations) | What is next |
| 12 | [Connect With Me](#connect-with-me) | Profile links |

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
- **Backend understanding:** REST-style endpoints, page routing and authenticated sessions.
- **Database integration:** user-scoped queries, paginated reads and all-or-nothing table replacement.
- **Software design:** reuse of the v1 calculation modules instead of rewriting the logic in the web layer.
- **Product thinking:** onboarding, clear error messages and explainable results.

---

## Upgrade From v1 to v2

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

![FinXplore system architecture](docs/architecture.png)

**Design principle:** `Upload -> Validate -> Clean -> Store -> Calculate -> Visualise`

---

## Database Schema

![FinXplore Supabase database schema](docs/database_schema.png)

- **`profiles`** holds the user's name, last login and onboarding progress.
- **`income`, `expenses`, `assets`, `liabilities`** hold the uploaded data, linked to each user by `user_id`.
- **Row Level Security** policies limit signed-in users to their own rows. The server's secret key bypasses these policies, so the Flask app also filters every data query by user ID.
- **`replace_user_rows`** is a database function that replaces a user's rows in one all-or-nothing step.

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
| Debt position | 40 | No Debt 40, Low Debt 30, Moderate 20, High Debt 10, Very High Debt 5 |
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
├── docs/                    # README diagrams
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

## Roadmap and Limitations

| Upgrade | Status |
|---------|--------|
| Database integration | Done |
| Interactive frontend and dashboards | Done |
| ML predictions (for example, expense forecasting) | Planned |
| RAG-based financial chatbot | Planned |

**Current limitations**

- **Recurring assets:** growth over time, such as regular SIP contributions, is not calculated automatically. Asset values change only when you edit or re-upload them.
- **Asset tracking:** live market data, such as current gold prices and the effect of inflation, is not yet included.
- **Loan tracking:** the remaining loan balance does not reduce automatically as EMIs are paid. It must be updated manually.
- **Data collection:** transactions are not categorised automatically. For example, a monthly EMI is not yet recognised as a debt payment and must be entered in the loans file.
- **Expense estimates:** monthly expense values are estimates based on fixed frequency multipliers.
- **Data uploads:** uploading a CSV replaces the existing table instead of adding to it, and files must follow the expected column names.
- **AI Chat:** the interface is ready, but the assistant does not answer questions yet.

These are the focus of upcoming updates.

---

## Connect With Me

**Harshad Thakur** | Data Science & Machine Learning

| Platform | Link |
|----------|------|
| LinkedIn | [harshad-thakur](https://www.linkedin.com/in/harshad-thakur-94a124341) |
| GitHub | [harshthak53-hue](https://github.com/harshthak53-hue) |
| Email | [harshadthakur.work@gmail.com](mailto:harshadthakur.work@gmail.com) |
