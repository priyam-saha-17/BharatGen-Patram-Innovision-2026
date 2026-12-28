# LedgerLens: bank statements that prove their own readings

Patram Innovision Hackathon, Track 1. Team: _names_. Code: _public repository link_.

## Problem

Accountants' offices in India collect bank statements from clients every month before they can write up the books. Someone opens each file and checks that it is the right client, account and month, that no page is missing, and that the figures can be used. A misread digit or a missing page is often found only when the books do not balance.

## Approach

LedgerLens is a web dashboard that we had already built for statement analysis. For this hackathon we replaced its Tesseract OCR step with Patram 1.5 and added the intake decision. **It runs in our own code through Patram's API, not in the Playground, so we submit a repository and a script instead of a workflow file.**

1. **Patram reads each page twice.** Once as a whole page, once as two enlarged halves with the columns in reverse order. It is told to write UNREADABLE instead of guessing. It also reads the account details.
2. **Rules prove each row.** A row is accepted only if both reads agree and previous balance + credit - debit = balance. Otherwise it goes to a person, or no value is offered.
3. **Rules decide about the statement.** CLEAR, RETURN to the client with the reason, or REVIEW by a person. Patram never makes this decision, so a note printed on the page cannot change it.

## Results

16 synthetic statements: 6 good ones (photocopied, slanted, shadowed) and 10 with a problem. The expected outcomes were written before Patram read any of them.

_Results table from `./track1.sh score`: LedgerLens against asking Patram for the decision in one question._

## Failures

_List every case that differs, and why._

Known limits: descriptions are read once and not proved. If a statement has a real gap in its balances, the rows after the gap go to a person. The test statements are synthetic and use two layouts, so accuracy on other banks' layouts is not measured.

## Next steps

Test more bank layouts and Hindi-English statements, and show the intake decision in the dashboard.
