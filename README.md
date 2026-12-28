# LedgerLens

Upload a bank statement and find out whether an accountant can use it. **BharatGen's Patram 1.5** reads the pages, arithmetic proves every row, and the statement comes out as **Clear**, **Return to the client** or **Review by a person**.

**[Live demo](https://ledgerlens-patram.onrender.com/)** · [Write-up](docs/writeup.md) · [Prediction models](docs/ml-models.md)

Patram Innovision Hackathon 2026, Track 1: Paperwork on autopilot. Team **DeepestMinds**: Ayan Sadhukhan, Neel Raval, Priyam Saha.

![A statement whose own balances do not add up goes to a person](docs/screenshots/intake-review.png)

## The problem

Accountants' offices collect bank statements from clients every month. Someone has to check each one: is it the right client and period, is a page missing, can the numbers be trusted? Many arrive as photocopies or phone photos, and one misread digit is enough to throw off the books.

## How it works

```mermaid
flowchart LR
  A[Statement<br>PDF, scan or photo] --> B[Patram 1.5<br>whole page]
  A --> C[Patram 1.5<br>two enlarged halves]
  B --> D{Same row twice?<br>Balance adds up?}
  C --> D
  D -->|yes| E[Proved rows]
  D -->|no| F[Rows for a person]
  E --> G[Fixed rules]
  F --> G
  G --> H[Clear / Return / Review]
  E --> I[XGBoost: category<br>and laundering risk]
```

1. **Patram reads each page twice**, the second time enlarged and with the columns in another order.
2. **Every row must prove itself.** Both reads must agree, and the previous balance plus the row's amount must give its balance.
3. **Fixed rules decide**, not the model, so text printed on a page cannot change the outcome.
4. **Two XGBoost models** then suggest a category and a laundering risk for each proved transaction. [How we trained them and how good they are](docs/ml-models.md).

## Try it

Open the [live demo](https://ledgerlens-patram.onrender.com/), which may take a minute to wake up. Click **Upload statement**, choose a sample to fill in the form, and click **Upload and review**. The demo is public, so do not upload a real statement.

The first sample is worth a look: 20 of its 162 printed balances do not add up. LedgerLens finds all 20.

![Transactions](docs/screenshots/transactions.png)

## Tech stack

| Part | Technology |
|---|---|
| **Document reading** | **BharatGen Patram 1.5 (`patram1.5-7B`) through its API**; pypdfium2 for the page images |
| Row proof and decision | Python rules |
| Categories and risk scores | XGBoost, scikit-learn |
| Backend | Python 3.12, FastAPI, SQLite or PostgreSQL |
| Dashboard | React 19, Vite 6 |
| Hosting | Docker on Render |

If Patram is not set up, the app falls back to pdfplumber and Tesseract.

## Run it

You need Python 3.12, Node.js 22 and Tesseract (`brew install tesseract libomp`, or `apt-get install tesseract-ocr libgomp1`).

```sh
git clone https://github.com/priyam-saha-17/BharatGen-Patram-Innovision-2026.git
cd BharatGen-Patram-Innovision-2026
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
npm ci --prefix web && npm run build --prefix web
cp patram.env.example patram.env    # then add your Patram key; Git ignores this file
python -m uvicorn ledgerlens.api:app --port 8765
```

Open http://127.0.0.1:8765. Run the tests with `python -m pytest -q`.

To host it, use [Render's deploy page](https://render.com/deploy?repo=https://github.com/priyam-saha-17/BharatGen-Patram-Innovision-2026) and enter your key as `PATRAM_API_KEY`. Uploads are kept until the service restarts. To keep them, remove `LEDGERLENS_TEMPORARY_DB` and set `LEDGERLENS_DATABASE_URL` to a PostgreSQL address.

## Data

- **Sample bank statements:** AgamiAI Inc., [Indian Bank Statement Synthetic Dataset](https://huggingface.co/datasets/AgamiAI/Indian-Bank-Statements/), Hugging Face, 2025, Apache 2.0. The files `data/samples/digital_*` come from it. The customers and banks are invented.
- **Test cases:** the statements in [`data/track1`](data/track1) and `data/samples/track1_*` are drawn by our own script, so that we know the right answer for each.
- **Training data:** [SAML-D](https://www.kaggle.com/datasets/berkanoztas/synthetic-transaction-monitoring-dataset-aml) and [synthetic-bank-dataset](https://github.com/mbazouz/synthetic-bank-dataset).
