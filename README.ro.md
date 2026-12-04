# Cine nu își plătește creditul? Analiză pe datele unei bănci reale

> **EN:** A learning project on credit risk, using real anonymized data from a Czech bank (682 loans, 1M+ transactions). Python ETL → PostgreSQL (CTEs, window functions) → logistic regression. Documentation in Romanian.

## Pe scurt

Am luat datele reale ale unei bănci din Cehia și am căutat răspunsul la o întrebare simplă: **se putea vedea dinainte care clienți nu își vor plăti creditul?**

Răspunsul scurt este da, în bună măsură:

- Clienții care au intrat pe minus în cont înainte de credit au ajuns, fără excepție, să aibă probleme cu plata.
- Cu cât rata lunară e mai mare, cu atât crește riscul: de la 6% la 19% credite neplătite.
- Vârsta, genul și zona în care locuiește clientul nu au contat aproape deloc.
- Modelul construit la final a recunoscut 14 din 19 credite neplătite pe care nu le mai văzuse.

![Ce contează pentru risc](grafic_coeficienti.png)

*Roșu: crește riscul. Verde: scade riscul. Cu cât bara e mai lungă, cu atât contează mai mult.*

## De ce am făcut proiectul

Este un proiect de învățare. Aveam deja un proiect cu un dashboard în Power BI și am vrut să încerc ceva mai aproape de ce face de fapt o bancă: să evalueze riscul unui credit. Pe parcurs am învățat SQL mai avansat și am construit primul meu model de predicție.

Am lucrat după o regulă: înainte de fiecare analiză am scris ce cred că o să iasă și abia apoi m-am uitat la rezultat. Unele ipoteze s-au confirmat, altele nu. Le-am păstrat pe toate, pentru că și un „nu contează” este un rezultat.

## Datele

Setul de date se numește „Berka” ([sursa](https://www.kaggle.com/datasets/marceloventura/the-berka-dataset)) și conține date reale, anonimizate, ale unei bănci din Cehia, din perioada 1993–1998.

| Ce conține | Câte |
|---|---|
| Credite | 682 |
| Conturi | 4 500 |
| Clienți | 5 369 |
| Tranzacții | 1 056 320 |

În total sunt 8 tabele legate între ele. Fiecare credit are un status care spune dacă a fost plătit sau nu. Din cele 682 de credite, **76 au fost neplătite sau cu datorii, adică 11%**. Pe acestea le-am numit „credite neplătite” în tot proiectul.

## Cum am lucrat

| Pasul | Ce am făcut | Fișierul |
|---|---|---|
| 1. Explorare | Am citit tabelele și am înțeles cum se leagă între ele | `explorare.py` |
| 2. Curățare | Am adus datele într-o formă bună și le-am încărcat în PostgreSQL | `etl.py`, `keys.sql` |
| 3. Analiză | Am comparat creditele plătite cu cele neplătite, din mai multe unghiuri | `analiza.sql` |
| 4. Model | Am construit un model care estimează riscul fiecărui credit | `model.py` |

Câteva lucruri pe care le-am rezolvat la curățare:

- datele calendaristice erau scrise ca numere (`930705` însemna 5 iulie 1993)
- genul clientului era „ascuns” în data nașterii: la femei, luna era adunată cu 50
- multe valori erau în cehă și le-am tradus (de exemplu `PRIJEM` înseamnă încasare)
- documentația nu se potrivea complet cu datele, așa că am verificat fiecare coloană în parte

**Regula cea mai importantă din analiză:** am folosit doar tranzacțiile de dinainte de acordarea creditului. Banca nu avea de unde să știe ce va face clientul după, deci nici analiza mea nu are voie să se uite acolo.

## Ce am descoperit

Întâi rezumatul, cu ipotezele pe care le-am scris înainte de fiecare analiză:

| Ce am crezut | Ce a ieșit |
|---|---|
| Rata lunară mare înseamnă risc mai mare | ✅ Da, clar |
| Suma creditului contează mai mult decât durata | ✅ Da |
| Clienții cu cont nou sunt mai riscanți | ✅ Da, cu prudență |
| Clienții tineri sunt mai riscanți | ❌ Nu |
| Șomajul mare din zonă înseamnă risc mai mare | ➖ Foarte puțin |
| Salariul mic din zonă înseamnă risc mai mare | ❌ Nu |
| Bărbații au mai multe credite neplătite | ❌ Nu |

### Soldul negativ este cel mai clar semnal

M-am uitat dacă soldul contului a coborât vreodată sub zero înainte de credit.

| | Clienți | Au avut sold negativ |
|---|---|---|
| Și-au plătit creditul | 606 | 0 |
| Nu l-au plătit | 76 | 27 |

Niciun client care și-a plătit creditul nu fusese vreodată pe minus. Semnalul este foarte sigur, dar prinde doar o treime din creditele neplătite. Pentru restul a trebuit să caut alte indicii.

### Clienții cu probleme aveau mai puțini bani în cont

Am comparat banii din cont cu rata lunară, adică pentru câte rate ajungeau banii clientului în momentul în care a luat creditul:

- clientul obișnuit care și-a plătit creditul avea bani pentru aproximativ **11 rate**
- clientul obișnuit care nu l-a plătit avea bani pentru aproximativ **4 rate**

### Cu cât rata e mai mare, cu atât crește riscul

Am împărțit creditele în 4 grupe egale, de la cele mai mici rate lunare la cele mai mari. Procentul de credite neplătite crește la fiecare pas.

![Rata creditelor neplătite pe grupe de rată lunară](grafic_rata_lunara.png)

### Suma contează mai mult decât durata

La aceeași durată, creditele cu sume mari au avut între 15% și 21% credite neplătite. Cele cu sume mici au avut între 0% și 9%. Durata singură nu a schimbat mare lucru.

### Conturile noi sunt mai riscante

Clienții care aveau contul deschis de mai puțin de 6 luni au avut 18% credite neplătite, față de aproximativ 10% la ceilalți. Explicația probabilă: banca știa prea puține despre ei. Grupul are doar 85 de credite, deci rezultatul trebuie luat cu prudență.

### Ce nu a contat

- **Vârsta.** Mă așteptam ca tinerii să fie mai riscanți. Toate grupele de vârstă au avut în jur de 11% credite neplătite.
- **Zona.** Salariul mediu din districtul clientului nu a făcut nicio diferență. Șomajul a făcut una foarte mică (10% față de 12%), care poate fi întâmplătoare.
- **Genul.** Femeile și bărbații au avut aproape același procent (11,8% și 10,5%).

Concluzia mea: **contează ce face clientul cu banii lui și cât de grea este rata față de ce are în cont. Nu contează cine este sau unde locuiește.**

## Modelul

După analiză, am vrut să văd dacă un model poate pune toate indiciile laolaltă. Am folosit o regresie logistică, un model simplu care dă fiecărui credit o probabilitate de neplată.

Ca să îl verific corect, l-am lăsat să învețe din 511 credite și l-am testat pe alte 171, pe care nu le văzuse niciodată.

| Rezultat pe cele 171 de credite de test | |
|---|---|
| Credite neplătite recunoscute | 14 din 19 |
| Credite neplătite ratate | 5 |
| Credite bune marcate greșit ca riscante | 31 |

Cum ar folosi o bancă un astfel de model: nu ca să refuze automat clienți, ci ca să aleagă dosarele care merită verificate mai atent. În loc de 171 de dosare, un analist s-ar uita la 45 și ar găsi acolo 14 din cei 19 clienți cu probleme.

Am repetat testul de 5 ori, pe împărțiri diferite ale datelor, ca să fiu sigur că rezultatul nu a fost noroc. Scorul mediu (AUC) a fost **0,84 din 1**, unde 0,5 înseamnă ghicit la întâmplare și 1 înseamnă perfect.

Modelul a confirmat și analiza: soldul negativ a ieșit de departe cel mai important indiciu, cum se vede în graficul de la început.

### De ce genul nu este în model

Am analizat genul doar ca să văd dacă există diferențe. Nu l-am pus în model și nu l-aș fi pus nici dacă ieșea o diferență: a decide un credit după gen ar fi discriminare. Oricum, datele arată că felul în care clientul își folosește contul spune mult mai mult despre el.

## Ce nu poate spune această analiză

- **Sunt puține credite neplătite.** 76 de cazuri ajung ca să vezi tiparele mari, dar cifrele exacte s-ar putea schimba pe un set mai mare de date.
- **Unele credite erau încă în derulare.** Le-am considerat bune dacă nu aveau datorii până în 1998, dar unele ar fi putut avea probleme mai târziu.
- **Am găsit legături, nu cauze.** Un sold mic apare mai des la creditele neplătite. Asta nu înseamnă că soldul mic le-a provocat.
- **Este o singură bancă,** din Cehia anilor '90. Rezultatele nu se aplică automat altor bănci sau altor perioade.

## Ce am folosit

- **Python:** pandas, NumPy, SQLAlchemy, scikit-learn, matplotlib
- **PostgreSQL și SQL:** CTE-uri, funcții fereastră (`ROW_NUMBER`, `NTILE`), `PERCENTILE_CONT`

## Fișierele proiectului

```
├── explorare.py         # explorarea celor 8 tabele
├── etl.py               # curățarea datelor și încărcarea în PostgreSQL
├── keys.sql             # legăturile dintre tabele (chei primare și străine)
├── analiza.sql          # cele 12 analize, fiecare cu întrebarea și rezultatul ei
├── model.py             # modelul, testarea lui și graficele
├── config_example.py    # model pentru fișierul cu parola bazei de date
├── grafic_coeficienti.png
├── grafic_rata_lunara.png
└── README.md
```

## Cum poți rula proiectul

1. Descarcă setul de date de la linkul din secțiunea **Datele** și pune fișierele CSV într-un folder `archive/`.
2. Creează în PostgreSQL o bază de date numită `berka`.
3. Fă o copie a fișierului `config_example.py`, numește-o `config.py` și scrie în ea parola ta de PostgreSQL.
4. Instalează bibliotecile: `pip install pandas numpy sqlalchemy psycopg scikit-learn matplotlib`
5. Rulează `python etl.py`, apoi `keys.sql` în PostgreSQL.
6. Rulează interogarea 7 din `analiza.sql`. Ea creează tabelul `loan_features`, din care citește modelul.
7. Rulează `python model.py`.

## Ce aș face mai departe

- aș adăuga în model vechimea contului, care a ieșit importantă în analiză
- aș încerca și alt tip de model și l-aș compara cu acesta
- aș calcula cât ar economisi banca dacă ar verifica în plus dosarele marcate de model

---

*Autor: Ban Mihai  · www.linkedin.com/in/mihai-ban-data.*
