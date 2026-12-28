# LedgerLens with Patram 1.5

Checks the bank statements that clients send to an accountant's office. BharatGen's Patram 1.5 reads the pages, arithmetic proves every row, and fixed rules decide: **Clear**, **Return to the client** or **a person checks it**.

Entry for the Patram Innovision Hackathon, Track 1. It extends our earlier project, [LedgerLens](https://github.com/priyam-saha-17/LedgerLens): Patram replaces its Tesseract OCR step, and the intake decision is new.

[Write-up](docs/track1-writeup.md) · [Test statements and expected outcomes](data/track1) · [Results](reports/track1)

![A statement for the wrong month is returned](docs/screenshots/intake-return.png)

| 16 new synthetic statements, final rules | LedgerLens | Patram asked for the decision directly |
|---|---|---|
| As expected | 16 of 16 | 6 of 16 |
| Problem statements wrongly cleared | 0 of 10 | 4 of 10 |

The two earlier test sets gave 14 of 16 each. The [write-up](docs/track1-writeup.md) lists every failure.

## Deploy

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/priyam-saha-17/BharatGen-Patram-Innovision-2026)

Render asks for one value, `PATRAM_API_KEY`. The demo is public: anyone with its address can see uploads and use your Patram quota, so upload only invented statements. Uploads are kept until the service restarts; the [Neon guide](docs/deploy-render-neon.md) shows how to keep them.

## Try it

1. Open the demo and click **Upload statement**.
2. Enter a **customer ID** and **account holder name**, then select one or more statements. Under **What was the client asked to send?**, enter the account number and dates to get the decision. The sample list gives these values for each test statement.
3. Review the **Overview**, inspect **Transactions**, and follow up on **Incidents**.
4. Open **How it works** to see the exact rules, models and technology used.

Supported uploads: PDF, CSV, Excel and JSON. Statements are grouped by customer ID; the dashboard shows the selected statement. Digital and scanned Arabic/AED fixtures are included alongside English/INR samples. Other languages and layouts may require review.

## Screenshots

Captured from the deployed app using the supplied demonstration statements.

### Overview

Money in, money out, net movement, monthly cash flow and items needing review.

![Overview dashboard](docs/screenshots/overview.png)

### Transactions

Search transactions, filter categories, open the source document and review predictions.

![Transaction review](docs/screenshots/transactions.png)

### Incidents

Review rule-based alerts and potential AML risks, update statuses and retain review history.

![Incident register](docs/screenshots/incidents.png)

### How it works

The extraction flow, exact technology stack, review rules and ML models.

![Rules and machine learning explanation](docs/screenshots/how-it-works.png)

## Read statements with Patram 1.5

LedgerLens can read every page as a picture with BharatGen's Patram 1.5 instead of Tesseract. It runs in LedgerLens through Patram's API, so there is no Playground workflow file.

1. Copy `patram.env.example` to `patram.env` and add your key.
2. `./track1.sh check` reads one test statement.
3. `./track1.sh run` reads the 16 statements of set C and prints the results table. `./track1.sh score` prints it again from the saved readings, without a key.

Patram reads each page twice: the whole page, then two enlarged halves with the columns in another order. A row is accepted only if both reads agree and the previous balance plus the row's amount gives its balance. The statement then gets one of three outcomes:

| Outcome | Meaning |
|---|---|
| CLEAR | Right client, account and months; every row proved; the rows reach the closing balance |
| RETURN | Wrong paper, client, account or months, or the end is missing |
| REVIEW | Something could not be proved, so a person looks |

The test statements and expected outcomes are in [`data/track1`](data/track1); all names and numbers are invented. With `LEDGERLENS_READER=patram` in `patram.env`, dashboard uploads are read by Patram too. The description of a row is read once and is not double-checked. `python -m scripts.patram_eval` compares the readings row by row with Tesseract.

## Run locally

Requires **Python 3.12**, **Node.js 22**, **Git** and **Tesseract OCR**. These commands are for macOS or Linux.

Install system dependencies:

```sh
# macOS
brew install tesseract libomp

# Ubuntu / Debian (use this instead of the macOS command)
sudo apt-get update
sudo apt-get install -y tesseract-ocr libgomp1
```

Clone and install:

```sh
git clone https://github.com/priyam-saha-17/BharatGen-Patram-Innovision-2026.git
cd BharatGen-Patram-Innovision-2026
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
npm ci --prefix web
npm run build --prefix web
```

Start the app:

```sh
source .venv/bin/activate
python -m uvicorn ledgerlens.api:app --host 127.0.0.1 --port 8765
```

Open **http://127.0.0.1:8765**. API docs: **http://127.0.0.1:8765/docs**. If that port is busy, choose another with `--port`.

The trained models and English/Arabic/Hindi OCR packs are included; no training is needed. Reading with Patram needs the key in `patram.env`; without it, Tesseract is used. Local data is saved in `data/ledgerlens.db` using SQLite. To stop the server, press **Ctrl+C**.

## Stack and deployment

| Layer | Technology |
|---|---|
| Dashboard | React 19, Vite 6, plain CSS, Lucide icons |
| API | Python 3.12, FastAPI, Uvicorn |
| PDF and OCR | Patram 1.5 through its API, pdfplumber, pypdfium2, OpenCV, Tesseract, pytesseract |
| Models | XGBoost, scikit-learn preprocessing, joblib artifacts |
| Storage | SQLite; Neon PostgreSQL with psycopg if set |
| Hosting | Render Docker service; `render.yaml` Blueprint |

The Docker build serves the dashboard and API together. To keep uploads across restarts, create a Neon project, remove `LEDGERLENS_TEMPORARY_DB` and set `LEDGERLENS_DATABASE_URL`. See the [Render + Neon setup guide](docs/deploy-render-neon.md) for the complete steps and public/protected access settings.

## Models and further reading

- [Transaction classification notebook](notebooks/01_transaction_classification.ipynb) — features, training, evaluation and saved outputs.
- [AML risk notebook](notebooks/02_aml_risk.ipynb) — preprocessing, model selection, threshold evaluation and saved outputs.
- [Training and data sources](docs/training-and-validation.md) — reproduction commands and licensing.
- [Customer and batch uploads](docs/customer-statements.md) · [Currencies, languages and OCR](docs/international-statements.md).

Model bundles are stored in `models/classifier.joblib` and `models/aml.joblib`. Financial calculations use integer minor units of the statement currency; currencies are not converted or combined. Alerts require analyst review and do not confirm fraud or money laundering. The models use synthetic training data and have not been independently validated for production use.

The upstream synthetic-data generator uses a **PolyForm Noncommercial** licence; this is an educational/noncommercial prototype. See the [training guide](docs/training-and-validation.md) before reusing its data commercially.

## Development checks

After activating the virtual environment:

```sh
python -m pytest -q
npm run build --prefix web
```

For frontend development, `npm run dev --prefix web` starts Vite at port 5174 and proxies API requests to the backend at port 8765.
