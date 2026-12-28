import React from 'react';
import './HowItWorks.css';
import stack from './technology-stack.json';
import architecture from './architecture.svg';

const AGAMI='https://huggingface.co/datasets/AgamiAI/Indian-Bank-Statements/';
const categories=['Salary','Business receipts','Common expenses','Internal transfers','Loan disbursements','Loan instalments','Refunds and reversals','Other'];
const decisions=[
 ['return','Return','It is not a bank statement; the holder’s name or account number is clearly different; it does not cover the dates asked for; or every row adds up but the last one does not reach the closing balance, so the end is missing.'],
 ['review','Review','Any row is not proved, a needed detail could not be read, the name or account number is almost the same (80% or more alike, so perhaps a misread), or the backup reader was used.'],
 ['clear','Clear','None of the above: the right client, account and dates, every row proved, and the closing balance reached.'],
];

const ruleChecks=[
 {name:'Large cash deposit',condition:'A credit is at least the configured amount and its normalized description contains CASH.',setting:'INR default: ₹1,00,000 or more. Other currencies: enabled only when an amount is configured.',outcome:'Incident for the transaction.'},
 {name:'Returned payment',condition:'The normalized description contains INSUFFICIENT FUNDS, BOUNCE, RETURNED or REJECT. Matching ignores case.',setting:'Text check; no amount threshold. Supported language phrases are normalized before matching.',outcome:'Incident for the transaction. The wording still needs human confirmation.'},
 {name:'Low balance',condition:'Any printed transaction balance is strictly below the configured minimum.',setting:'INR default: below ₹5,000. Other currencies: below zero unless a minimum is configured.',outcome:'One low-balance incident for the statement.'},
 {name:'Statement needs checking',condition:'A running or closing balance does not reconcile, required account information is missing, or a page/row could not be processed.',setting:'Opening balance + credits − debits must match closing balance. Every accepted running-balance step is checked too.',outcome:'One reconciliation incident for the statement; financial indicators are provisional.'},
];

export function AlertRules({account}){
 const configured=account?.risk_thresholds||{};
 return <>
  <div className="table-scroll"><table className="explanation-table"><thead><tr><th>Check</th><th>What triggers it</th><th>Setting</th><th>What happens</th></tr></thead><tbody>{ruleChecks.map(rule=><tr key={rule.name}><th scope="row">{rule.name}</th><td>{rule.condition}</td><td>{rule.setting}</td><td>{rule.outcome}</td></tr>)}</tbody></table></div>
  <p className="explanation-note">These are prototype review settings. They can be overridden for a statement; they are not regulatory reporting limits.</p>
  {account&&<div className="explanation-context"><strong>Selected statement · {account.currency}</strong><p>{configured.large_cash_credit!=null?`Cash deposit limit: ${configured.large_cash_credit} (${account.currency}).`:account.currency==='INR'?'Cash deposit limit: ₹1,00,000.':'Cash deposit amount check is not configured for this currency.'} {configured.low_balance!=null?`Low-balance minimum: ${configured.low_balance} (${account.currency}).`:account.currency==='INR'?'Low-balance minimum: ₹5,000.':'Low-balance minimum: zero.'}</p></div>}
 </>;
}

const link=(href,text)=><a href={href} target="_blank" rel="noreferrer">{text}</a>;

export default function HowItWorks({account}){
 const {classifier,aml}=stack.models;
 return <div className="how-it-works">
  <section className="card how-diagram"><div className="card-heading"><div><h2>From statement to decision</h2><p>Patram 1.5 reads, arithmetic proves each row, and fixed rules decide.</p></div></div><div className="how-diagram-scroll"><img src={architecture} alt="Patram 1.5 reads each page twice. A row is proved if both reads agree and the balance adds up. Fixed rules then give Clear, Return or Review. Two XGBoost models add suggestions for proved rows. If Patram is unavailable, a backup reader is used and the result is always Review."/></div></section>

  <div className="how-grid">
   <section className="card"><h3>Why read twice?</h3><p>A model can misread a digit and sound just as sure. We ask in two different ways, so the same mistake is unlikely twice. In our test on 460 rows, 20% of the rows accepted from one read were wrong. With both checks, none was.</p></section>
   <section className="card"><h3>When is a row proved?</h3><p>Both reads must give the same date, amount and balance, and:</p><p className="how-formula">previous balance + credit − debit = printed balance</p><p>Any other row goes to a person. The description is read once and is not proved.</p></section>
   <section className="card"><h3>If Patram is unavailable</h3><p>For a digital PDF, the backup reads the text stored in the file. For a scan or photo, it uses Tesseract. That is a single read, so the statement always goes to a person and is never cleared.</p></section>
  </div>

  <section className="card"><div className="card-heading"><div><h2>The fixed rules</h2><p>Checked in this order. Patram never makes the decision, so text printed on a page cannot change it.</p></div></div><dl className="how-rules">{decisions.map(([key,name,when])=><div key={key}><dt className={key}>{name}</dt><dd>{when}</dd></div>)}</dl></section>

  <div className="how-models">
   <section className="card"><h3>ML model 1: category</h3><p>Puts each proved transaction into one of eight categories:</p><div className="how-tags">{categories.map(c=><span key={c}>{c}</span>)}</div><dl><div><dt>Training</dt><dd>67,366 synthetic transactions, with Indian-style descriptions that we added</dd></div><div><dt>Model</dt><dd>XGBoost, {classifier.prediction_rounds} trees. Nine inputs: money in or out, amount, and seven word signals such as payroll, EMI or refund</dd></div><div><dt>Score</dt><dd>100% on synthetic test data that uses the same words as the training data. Expect less on real statements.</dd></div></dl><p>A score under 0.80, “Other” or “Internal transfers” is marked “Check category”.</p></section>
   <section className="card"><h3>ML model 2: laundering risk</h3><p>Scores how much a proved transaction looks like known laundering examples.</p><dl><div><dt>Training</dt><dd>5.7 million of the 9.5 million synthetic transactions in SAML-D, split by time</dd></div><div><dt>Model</dt><dd>XGBoost, {aml.prediction_rounds} trees. {aml.raw_features} inputs, such as amount, payment type, currencies, countries and time</dd></div><div><dt>Alert</dt><dd>At a score of {aml.threshold.toFixed(2)} or more, a person is asked to look</dd></div><div><dt>Score</dt><dd>All 165 alerts on the test set were right, but it found only 7.7% of the laundering. No alert proves nothing.</dd></div></dl></section>
  </div>

  <section className="card"><div className="card-heading"><div><h2>What creates an incident</h2><p>Four fixed checks, plus the laundering alert above. Incidents do not change Clear, Return or Review.</p></div></div><dl className="how-rules"><div><dt>Large cash deposit</dt><dd>₹1,00,000 or more, with “cash” in the description</dd></div><div><dt>Returned payment</dt><dd>The description says insufficient funds, bounce, returned or reject</dd></div><div><dt>Low balance</dt><dd>Any printed balance under ₹5,000</dd></div><div><dt>Needs checking</dt><dd>Balances do not add up, or something could not be read</dd></div></dl></section>

  <section className="card"><div className="card-heading"><div><h2>Datasets</h2><p>All of them are synthetic. No real customer data was used.</p></div></div><dl className="how-rules"><div><dt>Sample statements</dt><dd>{link(AGAMI,'Agami AI Indian Bank Statements dataset')} (Hugging Face, Apache 2.0). The samples named “Test case” are our own.</dd></div><div><dt>Category model</dt><dd>{link('https://github.com/mbazouz/synthetic-bank-dataset','synthetic-bank-dataset')} generator, plus our own cases</dd></div><div><dt>Laundering model</dt><dd>{link('https://www.kaggle.com/datasets/berkanoztas/synthetic-transaction-monitoring-dataset-aml','SAML-D')} (Kaggle)</dd></div></dl><p className="how-stack"><strong>Built with</strong> BharatGen Patram 1.5 (patram1.5-7B) through its API, Python, FastAPI, XGBoost, scikit-learn, Tesseract and React.</p></section>
 </div>;
}
