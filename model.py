import pandas as pd
from sqlalchemy import create_engine          
from config import DB_PASSWORD                
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, classification_report, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import StratifiedKFold, cross_val_score
import matplotlib.pyplot as plt


engine = create_engine(f"postgresql+psycopg://postgres:{DB_PASSWORD}@localhost:5432/berka")   

df = pd.read_sql("SELECT * FROM loan_features", engine)    



y = df["is_bad"]
X = df.drop(columns=["loan_id", "is_bad"])

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.25, random_state=42, stratify=y
)




# 1. scalarea
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)

# 2. modelul
model = LogisticRegression(class_weight="balanced", max_iter=1000)
model.fit(X_train_scaled, y_train)


# predictiile pe datele de test
y_pred = model.predict(X_test_scaled)                 # 0 sau 1
y_prob = model.predict_proba(X_test_scaled)[:, 1]     # probabilitatea de credit rau

print(confusion_matrix(y_test, y_pred))
print(classification_report(y_test, y_pred))
print("AUC:", round(roc_auc_score(y_test, y_prob), 3))

coeficienti = pd.Series(model.coef_[0], index=X.columns).sort_values()
print(coeficienti)

pipeline = make_pipeline(
    StandardScaler(),
    LogisticRegression(class_weight="balanced", max_iter=1000)
)

cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
scoruri = cross_val_score(pipeline, X, y, cv=cv, scoring="roc_auc")

print("AUC pe fiecare runda:", scoruri.round(3))
print("AUC mediu:", round(scoruri.mean(), 3), "+/-", round(scoruri.std(), 3))


df["grupa_rata"] = pd.qcut(df["payments"], 4, labels=["1. Mica", "2. Medie", "3. Mare", "4. Foarte mare"])
procente = df.groupby("grupa_rata", observed=True)["is_bad"].mean() * 100

fig, ax = plt.subplots(figsize=(8, 5))
ax.bar(procente.index, procente.values, color="steelblue")        
ax.set_title("Rata creditelor neplatite creste cu rata lunara")
ax.set_xlabel("Grupa ratei lunare")
ax.set_ylabel("Credite neplatite (%)")

for i, valoare in enumerate(procente.values):
    ax.text(i, valoare + 0.3, f"{valoare:.1f}%", ha="center")
    
plt.savefig("grafic_rata_lunara.png", dpi=150, bbox_inches="tight")
plt.show()

culori = ["firebrick" if c > 0 else "seagreen" for c in coeficienti.values]

fig, ax = plt.subplots(figsize=(8, 5))
ax.barh(coeficienti.index, coeficienti.values, color=culori)
ax.axvline(0, color="black", linewidth=0.8)
ax.set_title("Soldul negativ inainte de credit este cel mai puternic semnal de risc")
ax.set_xlabel("Coeficient (pozitiv = risc mai mare, negativ = risc mai mic)")

# valoarea scrisa la capatul fiecarei bare
for i, valoare in enumerate(coeficienti.values):
    ax.text(valoare + (0.05 if valoare > 0 else -0.05), i, f"{valoare:.2f}",
            va="center", ha="left" if valoare > 0 else "right")

ax.set_xlim(coeficienti.min() - 0.5, coeficienti.max() + 0.5)

plt.savefig("grafic_coeficienti.png", dpi=150, bbox_inches="tight")
plt.show()