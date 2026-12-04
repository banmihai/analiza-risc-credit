import pandas as pd
import numpy as np
from sqlalchemy import create_engine
from config import DB_PASSWORD

# ==============================================
# EXTRACT
# ==============================================
# citirea celor 8 tabele (bucla cu date = {})

tabele=["account","card","client","disp","district","loan","order","trans"]
date={}

for nume in tabele:
  cale=f"archive/{nume}.csv"
  df=pd.read_csv(cale,sep=";",low_memory=False)
  date[nume]= df
    
# ==============================================
# TRANSFORM
# ==============================================

  # --- Date calendaristice: YYMMDD -> data ---
  # bucla cu coloane_data (loan, account, trans) + card
coloane_data = {
    "loan": "loan_date",
    "account": "opened_date",
    "trans": "trans_date",
}

for tabel, coloana_noua in coloane_data.items():
    date[tabel][coloana_noua] = pd.to_datetime(date[tabel]["date"].astype(str), format="%y%m%d")
    date[tabel] = date[tabel].drop(columns=["date"])

        # card are alt format
date["card"]["issued_date"] = pd.to_datetime(date["card"]["issued"].astype(str), format="%y%m%d %H:%M:%S")
date["card"] = date["card"].drop(columns=["issued"])


  # --- Client: sex si data nasterii din birth_number ---
  # (la femei, luna este adunata cu 50)
birth_year= (date["client"]["birth_number"] // 10000 + 1900).astype(str)
birth_month_client=(date["client"]["birth_number"] // 100) % 100
birth_month = pd.Series(np.where(birth_month_client > 50, birth_month_client - 50, birth_month_client), index=date["client"].index) 
birth_month= birth_month.astype(str).str.zfill(2)                       
birth_day=((date["client"]["birth_number"] // 1) % 100).astype(str).str.zfill(2)          

date["client"]["birth_date"]=pd.to_datetime(birth_year + birth_month+ birth_day , format="%Y%m%d")   
date["client"]['gender']= np.where(birth_month_client > 50,"Female","Male")
date["client"] = date["client"].drop(columns=["birth_number"])

  # --- Traducerea valorilor din ceha in engleza ---

inlocuiri_account={
  "POPLATEK MESICNE":"Monthly Issuance",
  "POPLATEK TYDNE":"Weekly Issuance",
  "POPLATEK PO OBRATU":"Issuance After Transaction"
}
date["account"]['frequency']=date["account"]['frequency'].replace(inlocuiri_account)

inlocuiri_orders={
  'POJISTNE' : "Insurance Payment",
  'SIPO' : "Household Payment",
  'LEASING' : "Leasing Payment",
  'UVER' : "Loan Payment",
  np.nan:"Unknown",
  " ":"Unknown"
}
date["order"]['k_symbol']=date["order"]['k_symbol'].replace(inlocuiri_orders)

inlocuiri_trans_type={
  'PRIJEM' : "Credit",
  'VYDAJ' : "Debit",
  "VYBER": "Debit"
}
date['trans']['type']=date['trans']['type'].replace(inlocuiri_trans_type)

inlocuiri_trans_op={
  'VYBER KARTOU' : "Card Withdrawal",
  'VKLAD' : "Credit in Cash",
  'PREVOD Z UCTU' : "Collection from Another Bank",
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

  # --- Redenumire coloanelor din tabelul district si completare valori lipsa  ---
dictionar_district = {
    "A1"  : "district_id",              
    "A2"  : "district_name",            
    "A3"  : "region",                   
    "A4"  : "inhabitants",              
    "A5"  : "munic_under_499",          
    "A6"  : "munic_500_1999",           
    "A7"  : "munic_2000_9999",          
    "A8"  : "munic_over_10000",         
    "A9"  : "cities",                   
    "A10" : "urban_ratio",              
    "A11" : "avg_salary",               
    "A12" : "unemployment_1995",        
    "A13" : "unemployment_1996",        
    "A14" : "entrepreneurs_per_1000",   
    "A15" : "crimes_1995",              
    "A16" : "crimes_1996",              
}
date["district"] = date["district"].rename(columns=dictionar_district)


date["district"]["unemployment_1995"] = pd.to_numeric(date["district"]["unemployment_1995"], errors="coerce")
date["district"]["crimes_1995"] = pd.to_numeric(date["district"]["crimes_1995"], errors="coerce")
# un district nu are date pentru 1995,iar completam cu valorile din 1996
date["district"]["unemployment_1995"] = date["district"]["unemployment_1995"].fillna(date["district"]["unemployment_1996"])
date["district"]["crimes_1995"] = date["district"]["crimes_1995"].fillna(date["district"]["crimes_1996"])



# ==============================================
# LOAD
# ==============================================

engine = create_engine( f"postgresql+psycopg://postgres:{DB_PASSWORD}@localhost:5432/berka")

date["orders"] = date.pop("order")
for nume, df in date.items():
    df.to_sql(nume,engine, if_exists='replace', index=False,chunksize=10000)
    print(f"{nume} incarcat: {len(df)} randuri")