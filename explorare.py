import pandas as pd
import numpy as np






tabele=["account","card","client","disp","district","loan","order","trans"]
date={}

for nume in tabele:
  cale=f"archive/{nume}.csv"
  df=pd.read_csv(cale,sep=";",low_memory=False)
  date[nume]= df



inlocuiri_account={
  "POPLATEK MESICNE":"Monthly Issuance",
  "POPLATEK TYDNE":"Weekly Issuance",
  "POPLATEK PO OBRATU":"Issuance After Transaction"
}
date["account"]['frequency']=date["account"]['frequency'].replace(inlocuiri_account)

print(date["account"].head())

inlocuiri_orders={
  'POJISTNE' : "Insurance Payment",
  'SIPO' : "Household Payment",
  'LEASING' : "Leasing Payment",
  'UVER' : "Loan Payment",
  np.nan:"Unknown",
  " ":"Unknown"
}
date["order"]['k_symbol']=date["order"]['k_symbol'].replace(inlocuiri_orders)
print(date['order']['k_symbol'].value_counts(dropna=False))
print(date["order"].head())

inlocuiri_trans_type={
  'PRIJEM' : "Credit",
  'VYDAJ' : "Debit",
  "VYBER": "Debit"
}
date['trans']['type']=date['trans']['type'].replace(inlocuiri_trans_type)
inlocuiri_trans_op={
  'VYBER KARTOU' : "Card Withdrawal",
  'VKLAD' : "Credit in Cash",
  'PREVOD Z UCTU' : "from Another Bank",
  'VYBER' : "Withdrawal in Cash",
  'PREVOD NA UCET' : "Remittance to Another Bank",
  np.nan:"Unknown",
  " ":"Unknown"
}
date['trans']['operation']=date['trans']['operation'].replace(inlocuiri_trans_op)
inlocuiri_trans_k={
  'POJISTNE' : "Insurance Payment",
  'SLUZBY' : "Payment of Statement",
  'UROK' : "Interest Credited",
  'SANKC. UROK' : "Sanction Interest if Negative Balance",
  'SIPO' : "Household Payment",
  'DUCHOD' : "Old-age Pension Payment",
  'UVER': "Loan Payment",
  np.nan:"Unknown",
  " ":"Unknown"
}
date['trans']['k_symbol']=date['trans']['k_symbol'].replace(inlocuiri_trans_k)




dictionar_district = {
    "A1"  : "district_id",              # codul districtului
    "A2"  : "district_name",            # numele districtului
    "A3"  : "region",                   # regiunea
    "A4"  : "inhabitants",              # numar de locuitori
    "A5"  : "munic_under_499",          # nr. localitati cu < 499 locuitori
    "A6"  : "munic_500_1999",           # nr. localitati cu 500-1999 locuitori
    "A7"  : "munic_2000_9999",          # nr. localitati cu 2000-9999 locuitori
    "A8"  : "munic_over_10000",         # nr. localitati cu > 10000 locuitori
    "A9"  : "cities",                   # numar de orase
    "A10" : "urban_ratio",              # procentul populatiei urbane
    "A11" : "avg_salary",               # salariul mediu
    "A12" : "unemployment_1995",        # rata somajului 1995
    "A13" : "unemployment_1996",        # rata somajului 1996
    "A14" : "entrepreneurs_per_1000",   # antreprenori la 1000 de locuitori
    "A15" : "crimes_1995",              # numar de infractiuni 1995
    "A16" : "crimes_1996",              # numar de infractiuni 1996
}
date["district"] = date["district"].rename(columns=dictionar_district)


date["district"]["unemployment_1995"] = pd.to_numeric(date["district"]["unemployment_1995"], errors="coerce")
date["district"]["crimes_1995"] = pd.to_numeric(date["district"]["crimes_1995"], errors="coerce")
# un district nu are date pentru 1995 -> completam cu valorile din 1996
date["district"]["unemployment_1995"] = date["district"]["unemployment_1995"].fillna(date["district"]["unemployment_1996"])
date["district"]["crimes_1995"] = date["district"]["crimes_1995"].fillna(date["district"]["crimes_1996"])

print(date["district"].dtypes)
print(date["district"][["unemployment_1995", "crimes_1995"]].isna().sum())