
-- Analiza risc de credit (Berka) - interogari 




-- 1. Numarul de tranzactii inainte de credit, pentru fiecare credit

WITH tdate_before_ldate AS (
    SELECT loan.loan_id, loan.status, trans.trans_date, trans.trans_id
    FROM loan
    LEFT JOIN trans ON loan.account_id = trans.account_id
                   AND trans.trans_date < loan.loan_date
)
SELECT loan_id, status, COUNT(trans_id) AS nr_trans
FROM tdate_before_ldate
GROUP BY loan_id, status;


-- 2. Profilul contului inainte de credit: credite bune vs rele

WITH tdate_before_ldate AS (
    SELECT loan.loan_id, loan.status, trans.trans_date, trans.trans_id, trans.balance
    FROM loan
    LEFT JOIN trans ON loan.account_id = trans.account_id
                   AND trans.trans_date < loan.loan_date
),
profil AS (
    SELECT loan_id,
        CASE WHEN status IN ('B', 'D') THEN 1 ELSE 0 END AS is_bad,
        AVG(balance) AS avg_balance,
        MIN(balance) AS min_balance,
        COUNT(*) FILTER (WHERE balance < 0) AS nr_negative,
        COUNT(trans_id) AS nr_trans
    FROM tdate_before_ldate
    GROUP BY loan_id, status
)
SELECT is_bad,
    COUNT(*) AS nr_credite,
    ROUND(AVG(avg_balance)::numeric, 2) AS avg_balance,
    ROUND(AVG(min_balance)::numeric, 2) AS avg_min_balance,
    ROUND(AVG(nr_negative), 2) AS avg_nr_negative,
    COUNT(*) FILTER (WHERE nr_negative > 0) AS credite_cu_sold_negativ,
    ROUND(AVG(nr_trans), 1) AS avg_nr_trans
FROM profil
GROUP BY is_bad;



-- 3. Ultimul sold inainte de credit (functie fereastra)

WITH tdate_before_ldate AS (
    SELECT loan.loan_id, loan.status, trans.trans_date, trans.trans_id, trans.balance,
        ROW_NUMBER() OVER (PARTITION BY loan.loan_id
                           ORDER BY trans.trans_date DESC, trans.trans_id DESC) AS rn
    FROM loan
    LEFT JOIN trans ON loan.account_id = trans.account_id
                   AND trans.trans_date < loan.loan_date
)
SELECT loan_id, trans_date, balance, trans_id
FROM tdate_before_ldate
WHERE rn = 1;


-- 4. Ultimul sold si acoperirea ratei lunare: credite bune vs rele

WITH tdate_before_ldate AS (
    SELECT loan.loan_id, loan.status, loan.payments,
        trans.trans_date, trans.trans_id, trans.balance,
        ROW_NUMBER() OVER (
            PARTITION BY loan.loan_id
            ORDER BY trans.trans_date DESC, trans.trans_id DESC
        ) AS rn
    FROM loan
    LEFT JOIN trans
        ON loan.account_id = trans.account_id
       AND trans.trans_date < loan.loan_date
),
row_numbers AS (
    SELECT
        loan_id,
        status,
        trans_date,
        trans_id,
        CASE WHEN status IN ('B', 'D') THEN 1 ELSE 0 END AS is_bad,
        balance AS last_balance,
        balance / NULLIF(payments, 0) AS acoperire_rata
    FROM tdate_before_ldate
    WHERE rn = 1
)
SELECT
    is_bad,
    COUNT(last_balance) AS nr_credite,
    ROUND(AVG(last_balance)::numeric, 2) AS avg_last_balance,
    ROUND(AVG(acoperire_rata)::numeric, 2) AS avg_acoperire_rata,
    ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY acoperire_rata))::numeric, 2) AS mediana_acoperire_rata
FROM row_numbers
GROUP BY is_bad;


-- 5. Riscul in functie de rata lunara (4 grupe egale cu NTILE)

WITH grupe AS (
    SELECT
        loan_id,
        payments,
        status,
        CASE WHEN status IN ('B', 'D') THEN 1 ELSE 0 END AS is_bad,
        NTILE(4) OVER (ORDER BY payments) AS grupa_rata
    FROM loan
)
SELECT
    grupa_rata,
    MIN(payments) AS rata_minima,
    MAX(payments) AS rata_maxima,
    COUNT(*) AS nr_credite,
    SUM(is_bad) AS nr_rele,
    ROUND(AVG(is_bad) * 100, 2) AS procent_rele
FROM grupe
GROUP BY grupa_rata
ORDER BY grupa_rata;


-- 6. Riscul pe durata si suma in acelasi timp (tabel incrucisat)

WITH grupe AS (
    SELECT
        loan_id,
        duration,
        amount,
        CASE WHEN status IN ('B', 'D') THEN 1 ELSE 0 END AS is_bad,
        NTILE(3) OVER (ORDER BY amount) AS grupa_suma
    FROM loan
)
SELECT
    duration,
    grupa_suma,
    MIN(amount) AS suma_minima,
    MAX(amount) AS suma_maxima,
    COUNT(*) AS nr_credite,
    SUM(is_bad) AS nr_rele,
    ROUND(AVG(is_bad) * 100, 1) AS procent_rele
FROM grupe
GROUP BY duration, grupa_suma
ORDER BY duration, grupa_suma;



-- 7. VIEW loan_features: toate caracteristicile, un rand pentru fiecare credit

DROP VIEW IF EXISTS loan_features;
CREATE VIEW loan_features AS
WITH tdate_before_ldate AS (
    SELECT loan.loan_id, loan.status, loan.payments,
        trans.trans_date, trans.trans_id, trans.balance,
        ROW_NUMBER() OVER (
            PARTITION BY loan.loan_id
            ORDER BY trans.trans_date DESC, trans.trans_id DESC
        ) AS rn
    FROM loan
    LEFT JOIN trans
        ON loan.account_id = trans.account_id
       AND trans.trans_date < loan.loan_date
),
profil AS (
    SELECT loan_id,
        CASE WHEN status IN ('B', 'D') THEN 1 ELSE 0 END AS is_bad,
        ROUND(AVG(balance)::numeric, 2) AS avg_balance,
        MIN(balance) AS min_balance,
        COUNT(*) FILTER (WHERE balance < 0) AS nr_negative,
        COUNT(trans_id) AS nr_trans
    FROM tdate_before_ldate
    GROUP BY loan_id, status
),
row_numbers AS (
    SELECT
        loan_id,
        balance AS last_balance,
        ROUND(balance::numeric / NULLIF(payments, 0)::numeric, 2) AS acoperire_rata
    FROM tdate_before_ldate
    WHERE rn = 1
)
SELECT
    loan.loan_id,
    loan.amount,
    loan.duration,
    loan.payments,
    profil.is_bad,
    profil.avg_balance,
    profil.min_balance,
    profil.nr_negative,
    profil.nr_trans,
    row_numbers.last_balance,
    row_numbers.acoperire_rata
FROM loan
JOIN profil      ON loan.loan_id = profil.loan_id
JOIN row_numbers ON loan.loan_id = row_numbers.loan_id;


-- 8. Riscul pe grupe de varsta (varsta titularului la acordarea creditului)

WITH clienti_credite AS (
    SELECT loan.loan_id,
        CASE WHEN loan.status IN ('B', 'D') THEN 1 ELSE 0 END AS is_bad,
        EXTRACT(YEAR FROM AGE(loan.loan_date, client.birth_date)) AS varsta
    FROM loan
    JOIN disp   ON loan.account_id = disp.account_id
    JOIN client ON disp.client_id = client.client_id
    WHERE disp.type = 'OWNER'
),
grupe AS (
    SELECT loan_id,
        is_bad,
        varsta,
        CASE
            WHEN varsta < 30 THEN '1. Sub 30 ani'
            WHEN varsta < 45 THEN '2. Intre 30 si 44'
            WHEN varsta < 60 THEN '3. Intre 45 si 59'
            ELSE '4. 60 si peste'
        END AS grupa_varsta
    FROM clienti_credite
)
SELECT
    grupa_varsta,
    COUNT(loan_id) AS nr_credite,
    SUM(is_bad) AS nr_credite_rele,
    ROUND(SUM(is_bad)::numeric / NULLIF(COUNT(loan_id), 0) * 100, 2) AS procent_credite_rele
FROM grupe
GROUP BY grupa_varsta
ORDER BY grupa_varsta;



-- 9. Riscul dupa vechimea contului la acordarea creditului (in luni)

WITH vechime_cont AS (
    SELECT loan.loan_id, loan.loan_date, account.opened_date,
        CASE WHEN loan.status IN ('B', 'D') THEN 1 ELSE 0 END AS is_bad,
        EXTRACT(YEAR FROM AGE(loan.loan_date, account.opened_date)) * 12
          + EXTRACT(MONTH FROM AGE(loan.loan_date, account.opened_date)) AS vechime_luni
    FROM loan
    JOIN account ON loan.account_id = account.account_id
),
grupe_vechime AS (
    SELECT loan_id, loan_date, opened_date, is_bad, vechime_luni,
        CASE
            WHEN vechime_luni < 6  THEN '1. Sub 6 luni'
            WHEN vechime_luni < 12 THEN '2. Intre 6 si 11 luni'
            WHEN vechime_luni < 24 THEN '3. Intre 12 si 23 luni'
            ELSE '4. Peste 23 de luni'
        END AS grupe_pe_vechime
    FROM vechime_cont
)
SELECT grupe_pe_vechime,
    COUNT(loan_id) AS nr_credite,
    SUM(is_bad) AS nr_credite_rele,
    ROUND(SUM(is_bad)::numeric / NULLIF(COUNT(loan_id), 0) * 100, 2) AS procent_credite_rele
FROM grupe_vechime
GROUP BY grupe_pe_vechime
ORDER BY grupe_pe_vechime;



-- 10. Riscul dupa somajul din districtul clientului (1996)

WITH credite_district AS (
    SELECT
        loan.loan_id,
        CASE WHEN loan.status IN ('B', 'D') THEN 1 ELSE 0 END AS is_bad,
        district.unemployment_1996,
        district.avg_salary
    FROM loan
    JOIN disp     ON loan.account_id = disp.account_id
    JOIN client   ON disp.client_id = client.client_id
    JOIN district ON client.district_id = district.district_id
    WHERE disp.type = 'OWNER'
),
grupe AS (
    SELECT loan_id, is_bad, unemployment_1996,
        NTILE(3) OVER (ORDER BY unemployment_1996) AS grupa_somaj
    FROM credite_district
)
SELECT
    grupa_somaj,
    MIN(unemployment_1996) AS somaj_min,
    MAX(unemployment_1996) AS somaj_max,
    COUNT(loan_id) AS nr_credite,
    SUM(is_bad) AS nr_credite_rele,
    ROUND(AVG(is_bad) * 100, 2) AS procent_credite_rele
FROM grupe
GROUP BY grupa_somaj
ORDER BY grupa_somaj;


-- 11. Riscul dupa salariul mediu din districtul clientului

WITH credite_district AS (
    SELECT
        loan.loan_id,
        CASE WHEN loan.status IN ('B', 'D') THEN 1 ELSE 0 END AS is_bad,
        district.unemployment_1996,
        district.avg_salary
    FROM loan
    JOIN disp     ON loan.account_id = disp.account_id
    JOIN client   ON disp.client_id = client.client_id
    JOIN district ON client.district_id = district.district_id
    WHERE disp.type = 'OWNER'
),
grupe AS (
    SELECT loan_id, is_bad, avg_salary,
        NTILE(3) OVER (ORDER BY avg_salary) AS grupa_salariu
    FROM credite_district
)
SELECT
    grupa_salariu,
    MIN(avg_salary) AS salariu_min,
    MAX(avg_salary) AS salariu_max,
    COUNT(loan_id) AS nr_credite,
    SUM(is_bad) AS nr_credite_rele,
    ROUND(AVG(is_bad) * 100, 2) AS procent_credite_rele
FROM grupe
GROUP BY grupa_salariu
ORDER BY grupa_salariu;


-- 12. Riscul dupa genul titularului 

WITH gen AS (
    SELECT loan.loan_id,
        client.gender,
        loan.amount,
        CASE WHEN loan.status IN ('B', 'D') THEN 1 ELSE 0 END AS is_bad
    FROM loan
    JOIN disp   ON loan.account_id = disp.account_id
    JOIN client ON disp.client_id = client.client_id
    WHERE disp.type = 'OWNER'
)
SELECT gender,
    MIN(amount) AS credit_min,
    MAX(amount) AS credit_max,
    ROUND(AVG(amount)::numeric, 2) AS credit_mediu,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY amount) AS credit_median,
    COUNT(loan_id) AS nr_credite,
    SUM(is_bad) AS nr_credite_rele,
    ROUND(AVG(is_bad) * 100, 1) AS procent_rele
FROM gen
GROUP BY gender
ORDER BY gender;