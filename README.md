# Who doesn't repay their loan? An analysis of real bank data

> Versiunea în română: \[README.ro.md](README.ro.md)

## In short

I took real data from a Czech bank and looked for the answer to a simple question: **could the bank have seen in advance which clients would not repay their loans?**

The short answer is yes, to a good extent:

* Every client whose account balance went negative before the loan ended up having trouble repaying it.
* The higher the monthly payment, the higher the risk: from 6% to 19% unpaid loans.
* Age, gender and the area where the client lives made almost no difference.
* The model I built at the end recognized 14 of the 19 unpaid loans it had never seen before.

!\[What matters for risk\](grafic\_coeficienti.png)

*Red: increases risk. Green: decreases risk. The longer the bar, the more it matters.*

## Why I did this project

This is a learning project. I already had a project with a Power BI dashboard, and I wanted to try something closer to what a bank actually does: assessing the risk of a loan. Along the way I learned more advanced SQL and built my first prediction model.

I followed one rule: before each analysis, I wrote down what I expected to find, and only then looked at the result. Some hypotheses were confirmed, others were not. I kept all of them, because "it doesn't matter" is also a result.

## The data

The dataset is called "Berka" ([source](https://www.kaggle.com/datasets/marceloventura/the-berka-dataset)) and contains real, anonymized data from a Czech bank, covering 1993–1998.

|What it contains|How many|
|-|-|
|Loans|682|
|Accounts|4,500|
|Clients|5,369|
|Transactions|1,056,320|

There are 8 linked tables in total. Each loan has a status that says whether it was repaid or not. Of the 682 loans, **76 were unpaid or in debt, which is 11%**. I call these "unpaid loans" throughout the project.

## How I worked

|Step|What I did|File|
|-|-|-|
|1. Exploration|Read the tables and understood how they are linked|`explorare.py`|
|2. Cleaning|Brought the data into good shape and loaded it into PostgreSQL|`etl.py`, `keys.sql`|
|3. Analysis|Compared repaid and unpaid loans from several angles|`analiza.sql`|
|4. Model|Built a model that estimates the risk of each loan|`model.py`|

A few things I had to solve during cleaning:

* dates were stored as numbers (`930705` meant July 5, 1993)
* the client's gender was "hidden" in the birth date: for women, 50 was added to the month
* many values were in Czech, so I translated them (for example, `PRIJEM` means incoming payment)
* the documentation did not fully match the data, so I checked every column separately

**The most important rule of the analysis:** I only used transactions from before the loan was granted. The bank had no way of knowing what the client would do afterwards, so my analysis is not allowed to look there either.

## What I found

First the summary, with the hypotheses I wrote down before each analysis:

|What I expected|What came out|
|-|-|
|A high monthly payment means higher risk|✅ Yes, clearly|
|The loan amount matters more than its duration|✅ Yes|
|Clients with a new account are riskier|✅ Yes, with caution|
|Young clients are riskier|❌ No|
|High unemployment in the area means higher risk|➖ Very little|
|Low salaries in the area mean higher risk|❌ No|
|Men have more unpaid loans|❌ No|

### A negative balance is the clearest signal

I checked whether the account balance had ever dropped below zero before the loan.

||Clients|Had a negative balance|
|-|-|-|
|Repaid their loan|606|0|
|Did not repay it|76|27|

No client who repaid their loan had ever been in the red. The signal is very reliable, but it only catches a third of the unpaid loans. For the rest, I had to look for other clues.

### Clients with problems had less money in their account

I compared the money in the account with the monthly payment, meaning how many payments the client's balance could cover at the moment they took the loan:

* the typical client who repaid their loan had money for about **11 payments**
* the typical client who did not repay it had money for about **4 payments**

### The higher the payment, the higher the risk

I split the loans into 4 equal groups, from the lowest monthly payments to the highest. The share of unpaid loans rises at every step.

!\[Unpaid loan rate by monthly payment group](grafic\_rata\_lunara.png)

*Chart labels are in Romanian: the groups go from "Mica" (low) to "Foarte mare" (very high) monthly payment; the vertical axis is the share of unpaid loans.*

### The amount matters more than the duration

For the same duration, loans with large amounts had between 15% and 21% unpaid loans. Those with small amounts had between 0% and 9%. Duration alone did not change much.

### New accounts are riskier

Clients whose account had been open for less than 6 months had 18% unpaid loans, compared with about 10% for the others. The likely explanation: the bank knew too little about them. The group has only 85 loans, so the result should be read with caution.

### What did not matter

* **Age.** I expected young clients to be riskier. All age groups had around 11% unpaid loans.
* **Area.** The average salary in the client's district made no difference. Unemployment made a very small one (10% versus 12%), which may be due to chance.
* **Gender.** Women and men had almost the same share (11.8% and 10.5%).

My conclusion: **what matters is what clients do with their money and how heavy the payment is compared with what they have in the account. Who they are or where they live does not.**

## The model

After the analysis, I wanted to see whether a model could put all the clues together. I used logistic regression, a simple model that gives each loan a probability of not being repaid.

To check it fairly, I let it learn from 511 loans and tested it on another 171 that it had never seen.

|Result on the 171 test loans||
|-|-|
|Unpaid loans recognized|14 of 19|
|Unpaid loans missed|5|
|Good loans wrongly flagged as risky|31|

How a bank would use a model like this: not to reject clients automatically, but to pick the files that deserve a closer look. Instead of 171 files, an analyst would review 45 and find 14 of the 19 problem clients there.

I repeated the test 5 times, on different splits of the data, to make sure the result was not luck. The average score (AUC) was **0.84 out of 1**, where 0.5 means guessing at random and 1 means perfect.

The model also confirmed the analysis: the negative balance came out as by far the most important clue, as the chart at the top shows.

### Why gender is not in the model

I analyzed gender only to see whether there were differences. I did not put it in the model, and I would not have done so even if a difference had appeared: deciding a loan based on gender would be discrimination. In any case, the data shows that the way clients use their account says much more about them.

## What this analysis cannot tell

* **There are few unpaid loans.** 76 cases are enough to see the big patterns, but the exact figures could change on a larger dataset.
* **Some loans were still running.** I counted them as good if they had no debt by 1998, but some may have run into problems later.
* **I found associations, not causes.** A low balance appears more often with unpaid loans. That does not mean the low balance caused them.
* **It is a single bank,** in the Czech Republic of the 1990s. The results do not automatically apply to other banks or other periods.

## What I used

* **Python:** pandas, NumPy, SQLAlchemy, scikit-learn, matplotlib
* **PostgreSQL and SQL:** CTEs, window functions (`ROW\_NUMBER`, `NTILE`), `PERCENTILE\_CONT`

## Project files

```
├── explorare.py         # exploring the 8 tables
├── etl.py               # cleaning the data and loading it into PostgreSQL
├── keys.sql             # links between tables (primary and foreign keys)
├── analiza.sql          # the 12 analyses, each with its question and result
├── model.py             # the model, its testing and the charts
├── config\_example.py    # template for the database password file
├── grafic\_coeficienti.png
├── grafic\_rata\_lunara.png
├── README.md            # this file
└── README.ro.md         # Romanian version
```

Code comments and SQL notes are in Romanian.

## How to run the project

1. Download the dataset from the link in **The data** section and put the CSV files in an `archive/` folder.
2. Create a PostgreSQL database named `berka`.
3. Make a copy of `config\_example.py`, name it `config.py` and write your PostgreSQL password in it.
4. Install the libraries: `pip install pandas numpy sqlalchemy psycopg scikit-learn matplotlib`
5. Run `python etl.py`, then `keys.sql` in PostgreSQL.
6. Run query 7 from `analiza.sql`. It creates the `loan\_features` view, which the model reads from.
7. Run `python model.py`.

## What I would do next

* add the account age to the model, since it turned out to matter in the analysis
* try another type of model and compare it with this one
* estimate how much the bank would save by reviewing the files flagged by the model

\---

*Author: Ban Mihai · www.linkedin.com/in/mihai-ban-data.*

