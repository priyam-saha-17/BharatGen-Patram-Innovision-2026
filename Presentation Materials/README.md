# LedgerLens: bank statements that prove themselves

What team DeepestMinds submitted to the Patram Innovision Hackathon 2026.

| Material | File |
|---|---|
| Demo video | [LedgerLens-demo.mp4](LedgerLens-demo.mp4), with [subtitles](LedgerLens-demo.srt) |
| Deck | [PDF](LedgerLens-deck.pdf), [PowerPoint](LedgerLens-deck.pptx) |
| Two-page write-up | [LedgerLens-writeup.pdf](LedgerLens-writeup.pdf) |
| Snapshots | [Six pictures](snapshots) |
| Live demo | https://ledgerlens-patram.onrender.com/ |

**Theme:** Track 1: Paperwork on autopilot (BharatGen Playground, no code)

## Description

**The problem.** Accountants’ offices collect bank statements from clients every month. Before anyone writes up the books, a person opens each file and checks that it is the right client, account and period, that no page is missing, and that the numbers can be trusted. Many statements arrive as photocopies or phone photos, and one misread digit is enough to throw off the books.

**What LedgerLens does.** Upload a statement with the account and dates you asked for. LedgerLens answers with one of three outcomes, and the reasons:

- **Clear:** right client, account and dates, and every row is proved.
- **Return:** wrong paper, client, account or dates, or the end is missing.
- **Review:** something could not be proved, so a person checks the rows it names.

**How it uses Patram 1.5.** Patram reads each page twice: the whole page, then two enlarged halves with the columns in another order. A model can misread a digit and sound just as sure, but it is unlikely to make the same mistake in two different views. We accept a row only if both reads agree and previous balance + credit − debit equals the printed balance. Fixed rules then make the decision, not the model, so text printed on a page cannot change the outcome.

**If Patram is unavailable.** The app switches to a backup by itself: the text stored in a digital PDF, or Tesseract for a scan or photo. The backup reads only once, so its result is always Review, never Clear.

**Results.** We made 16 synthetic statements, 6 good and 10 with a problem such as a missing page or an altered amount, and wrote down the right decision for each one before the test. LedgerLens got all 16 right. Patram alone, simply asked to choose Clear, Return or Review, got 6 right and cleared 4 of the 10 problem statements. Two earlier rounds gave LedgerLens 14 of 16 each; we used them to improve the prompts and rules, then tested on these new statements. In a separate test on 460 rows from the Agami AI Indian Bank Statements dataset, 20% of the rows accepted from a single Patram read were wrong. LedgerLens accepted fewer rows (60% instead of 75%), and none of them was wrong.

**The ML layer.** Two XGBoost models suggest a category and a laundering risk for each proved transaction. The categories are salary, business receipts, common expenses, internal transfers, loan disbursements, loan instalments, refunds and reversals, and other. The category model was trained on 67,366 synthetic transactions and scored 100% on synthetic test data that uses the same words, so expect less on real statements. The risk model was trained on 5.7 million SAML-D transactions; its alerts were all right on the test set, but it found only 7.7% of the laundering cases, so it is a hint and nothing more. The app shows both predictions for every proved row. In our example statement, the highest risk score is 0.93, below the alert line of 0.97, so it has no alert. The models never affect the decision.

**How we built it.** We built this Track 1 entry as our own code, which calls Patram 1.5 through its API. It is not a Playground workflow, so there is no workflow file. The repository has the code, the test statements with their expected outcomes, and Patram’s saved readings.

**Data.** Sample bank statements: [Agami AI Indian Bank Statements dataset](https://huggingface.co/datasets/AgamiAI/Indian-Bank-Statements/), AgamiAI Inc., Hugging Face, 2025, Apache 2.0. We drew the other test statements ourselves. All of them are synthetic.

**Team DeepestMinds:** Priyam Saha (Senior Associate, Grant Thornton), Ayan Sadhukhan (SWE III, JP Morgan), Neel Raval (Engineering Lead, Odyssey Therapeia).

## Instructions to run

**In the browser**

1. Open https://ledgerlens-patram.onrender.com/. It may take a minute to wake up.
2. Click **Upload**.
3. Under **Try a sample**, choose a statement. It fills in the whole form.
4. Click **Upload and review**. One page takes about 15 seconds; the 6-page sample takes under a minute.
5. To use your own PDF, JPG or PNG, choose the file and enter the holder, account number and dates yourself. The demo is public, so please do not upload a real statement.

**On your computer**

You need Python 3.12, Node.js 22, Tesseract and a Patram API key.

```sh
git clone https://github.com/priyam-saha-17/BharatGen-Patram-Innovision-2026.git
cd BharatGen-Patram-Innovision-2026
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
npm ci --prefix web && npm run build --prefix web
cp patram.env.example patram.env    # then add your Patram key
python -m uvicorn ledgerlens.api:app --port 8765
```

Then open http://127.0.0.1:8765.
