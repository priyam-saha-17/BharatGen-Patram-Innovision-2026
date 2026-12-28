# The prediction models

After Patram has read a statement and the rules have proved its rows, two XGBoost models look at the proved transactions. They suggest what a person should look at. They play no part in the Clear, Return or Review decision.

## 1. Transaction category

Puts each transaction into one of eight categories: salary, business receipts, common expenses, internal transfers, loan disbursements, loan instalments, refunds and reversals, or other.

- **Data:** 107,957 labelled synthetic transactions. 100,997 come from the [synthetic-bank-dataset](https://github.com/mbazouz/synthetic-bank-dataset) generator; the rest are extra cases that it lacked. We rewrote the narrations in Indian bank style (UPI, NEFT, IMPS).
- **Split:** by customer, so no customer is in more than one part: 67,366 rows to train, 18,494 to validate, 22,097 to test. One style of narration was kept out of training.
- **Inputs:** nine. Credit or debit, the log of the amount, and seven yes/no signals from the narration, such as payroll, rent or bill, EMI, and refund.
- **Model:** XGBoost, 80 trees, depth 3, learning rate 0.1. Rare categories get more weight.
- **Score:** 100% on the synthetic test set. This is not an accuracy for real statements. The seven signals follow the same words that the generator uses, and the test set guided our choice of inputs.
- **In use:** a prediction scored below 0.80, or put in "other" or "internal transfers", is marked for a person to check. A correction is saved with its reason. On our worked example, 58 of the 131 proved rows went to "other", mostly payments from companies that do not say what they are for.

Notebook: [01_transaction_classification.ipynb](../notebooks/01_transaction_classification.ipynb)

## 2. Money laundering risk

Scores how much a transaction resembles the laundering examples in a public dataset.

- **Data:** [SAML-D](https://www.kaggle.com/datasets/berkanoztas/synthetic-transaction-monitoring-dataset-aml), 9,504,852 synthetic transactions. About 1 in 1,000 is laundering.
- **Split:** by time. The first 60% (5,705,821 rows) trains the model, the next 20% chooses the model and its cut-off, and the last 20% (1,898,141 rows) tests it.
- **Inputs:** 18, including amount, payment type, currencies, bank countries, time and day. Account numbers and the laundering type are left out, because they would give the answer away.
- **Model:** XGBoost, 51 rounds, depth 8, learning rate 0.08, with extra weight on the rare laundering cases. We also tried adding artificial laundering cases (SMOTENC), which did not help.
- **Score on the test set:** precision 100%, recall 7.7%, ROC-AUC 0.81, average precision 0.098. It raised 165 alerts, all correct, and **missed 1,971 of 2,136 laundering transactions**.

So an alert is worth a look, but no alert proves nothing. A lower cut-off finds 89% of the cases, but then it flags more than half of all transactions. A single transaction says little about laundering; a better model would need each account's history. The data is mostly from the UK, so these scores say nothing certain about Indian statements.

Notebook: [02_aml_risk.ipynb](../notebooks/02_aml_risk.ipynb). It started from the public notebook [aml-prediction](https://www.kaggle.com/code/gbiamgaurav/aml-prediction) (Apache 2.0). We removed the laundering type from its inputs and split the data before adding artificial cases, because both had made its scores look better than they were.

## Train them again

```sh
git clone https://github.com/mbazouz/synthetic-bank-dataset.git vendor/synthetic-bank-dataset
git -C vendor/synthetic-bank-dataset checkout 7418fa18ebc261c81a0133ead633d63e84a03cf9
PYTHONPATH=vendor/synthetic-bank-dataset python -m bank_gen.main --country uk --customers 120 --start 2024-01-01 --end 2024-12-31 --seed 4242 --output data/generated/upstream --format csv
python -m scripts.build_training_data
python -m scripts.train_classifier
python -m scripts.download_saml
```

Then run the second notebook. The trained models are in [`models`](../models), so none of this is needed to use the app.

The synthetic-bank-dataset generator has a PolyForm Noncommercial licence, so this project is a noncommercial prototype.
