# LedgerLens: bank statements that prove their own readings

Patram Innovision Hackathon, Track 1. Team DeepestMinds: Priyam Saha, Ayan Sadhukhan, Neel Raval. Code: https://github.com/priyam-saha-17/BharatGen-Patram-Innovision-2026 · Demo: https://ledgerlens-patram.onrender.com/

## Problem

Accountants' offices in India collect bank statements from clients every month before they can write up the books. Someone opens each file and checks that it is the right client, account and month, that no page is missing, and that the figures can be used. A misread digit or a missing page is often found only when the books do not balance.

## Approach

LedgerLens is a web app. An accountant uploads a client's statement with the account and dates they asked for, and gets a decision with its reasons. **It runs in our own code through Patram's API, not in the Playground, so we submit this repository instead of a workflow file.**

1. **Patram reads each page twice.** Once as a whole page, once as two enlarged halves with the columns in reverse order. A third question asks only whether each row is a debit or a credit. Patram is told to write UNREADABLE instead of guessing. On page 1 it also reads the account details.
2. **Rules prove each row.** A row is accepted only if both reads agree and previous balance + credit - debit = balance. Otherwise it goes to a person, or no value is offered.
3. **Rules decide about the statement.** CLEAR, RETURN to the client with the reason, or REVIEW by a person. Patram never makes this decision, so a note printed on the page cannot change it.

Two reads, because a model can misread a digit and sound just as sure; the same mistake twice, in two different views, is unlikely. If Patram is unavailable, a backup reads the PDF's own text or, for a scan or photo, uses Tesseract. That is one read, so the outcome is always REVIEW.

## Results

Each set has 16 synthetic statements: 6 good ones, some of them photocopied, slanted or shadowed, and 10 with a problem, such as another client, a missing page or an altered amount. The expected outcomes were written before Patram read them. "Patram alone" is the same model asked for the decision in one question.

| Set | As expected | Problem cases wrongly cleared | Good cases held back | Patram alone |
|---|---|---|---|---|
| A, first run | 14 of 16 | 0 of 10 | 2 of 6 | 6 of 16, 3 wrongly cleared |
| B, new statements | 14 of 16 | 0 of 10 | 1 of 6 | 7 of 16, 1 wrongly cleared |
| **C, new statements, final rules** | **16 of 16** | **0 of 10** | **0 of 6** | 6 of 16, 4 wrongly cleared |

We improved the prompts and rules after sets A and B. They were fixed in commit `d2dacae`, before set C was read. A statement takes about 13 seconds.

We also compared single rows on four pages of the public [Agami AI Indian Bank Statements dataset](https://huggingface.co/datasets/AgamiAI/Indian-Bank-Statements/), each in four conditions (460 rows):

| Reader | Clean | Photocopied | Worn | Wrong rows among those accepted |
|---|---|---|---|---|
| Tesseract, a standard OCR engine | 80% | 0% | 0% | none |
| Patram, one read, everything accepted | 69% | 95% | 70% | 20% |
| **LedgerLens with Patram** | 64% | 61% | 51% | **none** |

The percentages are the rows accepted without a person. Patram makes bad scans usable, and the two proofs removed every wrong row on these pages. The fourth condition, a printed instruction to the software, changed no LedgerLens result.

**Worked example.** Statement 00001 (layout 1) of the Agami AI Indian Bank Statements dataset has 6 pages and 162 rows. LedgerLens accepted 131 rows, all correct, and sent 31 to a person. In 20 of the 31, the statement's own printed balances do not add up, and these are all the breaks it contains. In the other 11, Patram's two readings differed. The decision is REVIEW, in under a minute on the live demo.

## After the decision

Two XGBoost models suggest a category and a laundering risk for each proved transaction. The category model was trained on 67,366 synthetic transactions. The risk model was trained on 5.7 million; its alerts were all correct on the test set, but it found only 7.7% of the laundering cases. They never affect the decision. Details: `docs/ml-models.md`.

## Failures

- **Clean pages:** Tesseract still accepts more rows than LedgerLens with Patram (80% against 64%). Patram leaves out or mixes up rows on dense pages.
- **Set B, case 01:** a clean statement went to a person, because the amounts of five rows did not lead to their balances.
- **Set B, case 10:** the last page was missing. We expected RETURN and got REVIEW, because one row was also unproved.
- **Limits:** a row's description is read once and is not proved. After a real gap in the balances, the rows that follow go to a person. Our statements are synthetic and use two layouts, so accuracy on other banks' layouts is not measured.

## Next steps

Test more bank layouts and Hindi-English statements, and read dense pages in smaller strips.
