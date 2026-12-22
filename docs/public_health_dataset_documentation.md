# Public-Health Mortality Dataset Documentation (Phase 9)

> **Module Separation Notice:** This dataset is strictly for **Module C (Global Public-Health Mortality Analytics)**. It is completely independent of the individual ILPD patient risk assessment model.

---

## 1. Official Data Source & License
- **Source:** World Health Organization — Global Health Observatory (GHO) OData API (`https://ghoapi.azureedge.net/api`)
- **License & Terms:** WHO Open Data / **CC BY 4.0 IGO** (`https://www.who.int/about/policies/publishing/data-policy`) — requires attribution and prohibits misleading clinical claims.
- **Reproducible ETL Script:** [ml/src/public_health_etl.py](file:///d:/Jaundice-AI/ml/src/public_health_etl.py)

---

## 2. Acquired Indicators (Kept Strictly Separate)

| Processed File | WHO Indicator Code | Indicator Definition | Year Range | Clean Rows | Missing Numeric Drops | Coverage |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| [cirrhosis_country_sex_age_2019.csv](file:///d:/Jaundice-AI/data/public_health/processed/cirrhosis_country_sex_age_2019.csv) | `SA_0000001457` | Age-standardized liver cirrhosis death rates per 100,000 | `2019` | `1,080` | `0` | `180` countries × `3` sexes × `2` age groups (`15+ years`, `All ages`) |
| [cirrhosis_historical_trends.csv](file:///d:/Jaundice-AI/data/public_health/processed/cirrhosis_historical_trends.csv) | `SA_0000001457_ARCHIVED` | Archived age-standardized cirrhosis death rates per 100,000 (15+) | `2000–2005, 2012` | `1,071` | `35` | `107` countries × `3` sexes |
| [hepatitis_mortality_trends.csv](file:///d:/Jaundice-AI/data/public_health/processed/hepatitis_mortality_trends.csv) | `HEPATITIS_DEATHS_RATE` | Chronic hepatitis B & C deaths per 100,000 population | `2015–2024` | `252` | `0` | Global, WHO Regions, and reporting countries |
| [hbv_deaths_by_country_2022.csv](file:///d:/Jaundice-AI/data/public_health/processed/hbv_deaths_by_country_2022.csv) | `HEPATITIS_HBV_DEATHS_NUM` | Deaths caused by chronic hepatitis B (absolute count) | `2022` | `159` | `0` | `159` countries |

---

## 3. Unavailable Indicators (Displayed Honestly as Unavailable)
The selected WHO GHO endpoints do **not** publish:
1. Granular 5-year age brackets (only `15+ years` and `All ages` exist in `SA_0000001457`).
2. Absolute cirrhosis death counts or population denominators inside `SA_0000001457`.
3. Non-viral jaundice incidence / total global disease case counts.
