# LedgerLens

Upload a bank statement and find out whether an accountant can use it. Patram 1.5 reads the pages, arithmetic proves every row, and the statement comes out as **Clear**, **Return to the client** or **Review by a person**.

**[Open the live demo](https://ledgerlens-patram.onrender.com/)** (it may take a minute to wake up). The upload form has sample statements and the values to enter with them.

Built for the Patram Innovision Hackathon, Track 1. [Write-up](docs/track1-writeup.md) · [Test statements](data/track1) · [Results](reports/track1)

![A statement for the wrong month is returned to the client](docs/screenshots/intake-return.png)

## How it works

1. **Patram reads each page twice**: the whole page, then two enlarged halves with the columns in another order.
2. **Every row must prove itself.** Both reads must agree, and the previous balance plus the row's amount must give its balance.
3. **Fixed rules decide**, not the model, so text printed on a page cannot change the outcome.

| Outcome | Meaning |
|---|---|
| Clear | Right client, account and dates, and every row is proved |
| Return | Wrong paper, client, account or dates, or the end is missing |
| Review | Something could not be proved, so a person looks |

The dashboard also shows cash flow, transaction categories and possible risks to follow up.

## Results

16 synthetic statements, with the expected outcomes written before Patram read them:

| | LedgerLens | Patram asked to decide by itself |
|---|---|---|
| As expected | 16 of 16 | 6 of 16 |
| Problem statements wrongly cleared | 0 of 10 | 4 of 10 |

Two earlier sets gave 14 of 16 each. The [write-up](docs/track1-writeup.md) lists the failures and limits. To print the table again from the saved readings, run `./track1.sh score`; `./track1.sh run` reads the statements again with your key.

## Tech stack

| Part | Technology |
|---|---|
| **Document reading** | **BharatGen Patram 1.5 (`patram1.5-7B`) through its API**; pypdfium2 for the page images |
| Row proof and decision | Python rules |
| Categories and risk scores | XGBoost, scikit-learn |
| Backend | Python 3.12, FastAPI |
| Dashboard | React 19, Vite 6 |
| Storage | SQLite, or Neon PostgreSQL |
| Hosting | Docker on Render |
| Fallback when Patram is not set up | pdfplumber, OpenCV, Tesseract |

## Screenshots

| | |
|---|---|
| ![Clear statement](docs/screenshots/intake-clear.png) | ![Statement that needs review](docs/screenshots/intake-review.png) |
| ![Transactions](docs/screenshots/transactions.png) | ![How it works](docs/screenshots/how-it-works.png) |

## Deploy

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/priyam-saha-17/BharatGen-Patram-Innovision-2026)

Render asks for one value, `PATRAM_API_KEY`. The demo is public, so upload only invented statements. Uploads are kept until the service restarts; the [Neon guide](docs/deploy-render-neon.md) shows how to keep them.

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

To read with Patram, copy `patram.env.example` to `patram.env` and add your key. Git ignores that file. Without it, Tesseract is used. Local data is saved in `data/ledgerlens.db` using SQLite. To stop the server, press **Ctrl+C**.

Run the tests with `python -m pytest -q`.

## Good to know

The category and risk models are trained on synthetic data and only suggest what to look at. The generator of that data has a **PolyForm Noncommercial** licence, so this is a noncommercial prototype. See [training and data sources](docs/training-and-validation.md).
