# FinSight

A Django portfolio project for tracking **fictional** personal finances. The six requested modules are implemented: registration/authentication and private transaction CRUD; CSV validation/preview/duplicate warnings; two category classifiers; dashboard; REST API; tests and CI configuration.

## Quick start (macOS / Linux)
 
Prerequisite: Python 3.14 (the original development tests ran on Python 3.12). Clone the repository and run the automated local setup:
 
```bash
git clone https://github.com/anshul-cyber04/FinSight.git
cd FinSight
bash setup.sh
source .venv/bin/activate
source .env
python manage.py runserver
```
 
Visit http://127.0.0.1:8000/ and register with fictional credentials. Then choose **CSV import**, upload `data/sample_transactions.csv`, review the preview, and confirm. Open Dashboard to see the charts. No external network calls are made by the app during use. Internet is needed for the initial dependency installation.

On subsequent sessions, start with:

```bash
cd /path/to/FinSight
source .venv/bin/activate
source .env
python manage.py runserver
```

Use Ctrl+C to stop the server. `setup.sh` preserves an existing local database and secret key. Do not upload `.env`, `.venv` or `db.sqlite3` to GitHub. This is a **local-only development application**, not production-ready or suitable for real financial information. The local default is DEBUG=True, with a loopback-only host allowlist. Django admin is for local administration, not part of the user UI.

## Functionality

- **Authentication:** Django's built-in password hashing and validation, login-required views, POST-based logout, CSRF tokens.
- **Transactions:** Explicit income/expense type; positive `DecimalField(max_digits=12, decimal_places=2)` amount, date, merchant, description, category. Every user-facing transaction queryset is filtered by authenticated owner. Edit/delete of another user's record returns 404.
- **CSV:** UTF-8, comma-separated, 1 MB / 500-row limit. Required columns are `date,merchant,amount,kind`; optional `description,category`. Dates are YYYY-MM-DD. Kind is `income` or `expense`. Category codes: `food,transport,shopping,bills,entertainment,salary,other`. All rows must validate before confirmation. Preview is stored in the user's session with a single-use confirmation token. Duplicate warning compares normalized merchant, description, date, amount and type for the current user (category ignored) and within the file. Matching rows are skipped. This is a heuristic, not a bank transaction ID or a concurrency-safe uniqueness guarantee; genuinely identical purchases can be skipped. Add such purchases manually if needed.
- **Categorization:** On Add/Edit, click Suggest category, compare keyword and ML predictions, choose a suggestion or select a different category. Corrections are saved on the transaction but do not retrain the model.
- **Dashboard:** User-specific, exact Decimal sums in Python, all-time totals, last 12 months with activity (missing months omitted), and all-time expense shares. One currency, INR. CSS chart bars show income and expense trends with numerical amounts.
- **API:** authenticated Django REST Framework session API; browser UI available at `/api/transactions/`. No token endpoint, no anonymous access. POST/PATCH/DELETE with session authentication require a valid CSRF token. Owner is always assigned server-side and cannot be changed by API input.

### API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/transactions/ | List your records (paginated) |
| POST | /api/transactions/ | Add a record |
| GET | /api/transactions/{id}/ | Retrieve your record |
| PUT/PATCH | /api/transactions/{id}/ | Replace/update your record |
| DELETE | /api/transactions/{id}/ | Delete your record |

Example request body (fictional amounts):

```json
{"date":"2026-12-01","merchant":"Amber Spoon","description":"Lunch","amount":"180.00","kind":"expense","category":"food"}
```

## ML methodology and limitations

The labeled corpus is generated from 7 categories, 5 fictional merchant names per category and 3 template descriptions per merchant. It is visible in `data/synthetic_categorization.csv`; the canonical source is `transactions/categorizer.py`. For each category, the first 3 merchants are assigned to training (21 groups, 63 rows total), and the last 2 are assigned to test (14 groups, 42 rows). No merchant occurs in both. TF-IDF and Logistic Regression are fit exclusively on training examples; both methods are evaluated on the identical holdout. The model used for suggestions is that training-only model.

Run:

```bash
python manage.py evaluate_categorizers
```

The development run produced accuracy 1.000 and macro F1 1.000 for each method. This is **not** a real-world performance claim. The toy dataset repeats generic category words across merchant groups, rules use those same generic words, the test set is tiny, and labels are deterministic. No bank statements, real users, out-of-distribution validation, or user feedback were collected. It demonstrates the pipeline and evaluation discipline, not predictive usefulness in production.

## Verification

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test -v 2
python manage.py evaluate_categorizers
```

26 automated tests passed in the development environment (Python 3.12, Django 5.2.20); tests cover registration and password hashing, login/logout, unauthorized access, amount validation, cross-user website/API read and write protection, CSV confirmation and duplicate warnings, exact dashboard sums, and the merchant-disjoint split. See `VERIFICATION.txt`. GitHub Actions is configured for Python 3.12 and 3.14; the remote workflow has not yet run. All nine pinned dependency wheels were successfully downloaded for CPython 3.14 on Intel macOS 12 (including NumPy, SciPy and scikit-learn), but the macOS runtime itself was not available to test.

## Architecture

```
config/                   Django settings and routes
accounts/                 Registration, login, logout, authentication tests
transactions/             Model, forms, private views, CSV import, reporting, API, tests
  categorizer.py           Synthetic dataset and classification pipelines
  migrations/              Database migration
templates/base.html        Shared layout
static/style.css           Responsive interface and chart styles
data/                      Fully fictional example CSVs
.github/workflows/ci.yml   Automated checks on GitHub
setup.sh                   Local environment setup
```

## GitHub and interview prep

From the extracted new folder, run `git init -b main`, `git add .`, inspect `git status` for ignored secrets/database, and commit. Create your own GitHub repository and push only when you have reviewed the source and tests. Do not present this as entirely independent work; describe what you learned, reviewed, and can explain. See INTERVIEW.md for 3 questions per module.
