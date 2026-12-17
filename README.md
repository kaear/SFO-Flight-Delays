# What makes SFO departures late? Fog and the 2026 runway closure

A data project that joins 184,363 SFO departures (April 2025 to June 2026) to airport weather, measures how fog and a runway closure relate to late departures, and predicts delays an hour ahead.

**Built with:** Python, pandas, PostgreSQL, SQL, scikit-learn, Streamlit, Altair, pytest

## Findings

"Late" means leaving the gate 15 or more minutes after schedule.

**1. Late departures nearly doubled in spring 2026.** SFO closed Runway 1R on March 30, 2026, and new FAA landing limits began at the same time.

| Month | 2025 | 2026 |
|---|---|---|
| April | 13.7% | 26.6% |
| May | 17.5% | 31.7% |
| June | 19.9% | 36.2% |
| **All three** | **17.1%** | **31.6%** |

**2. Fog is linked to more late departures, but only a fair comparison shows it.** Fog is concentrated at times of day when delays are lower, so raw averages hide it. Compared within the same hours:

| Period | Low cloud or fog | Clear | Gap |
|---|---|---|---|
| Before March 30, 2026 | 16.5% | 13.2% | +3.3 points |
| From March 30, 2026 | 25.5% | 21.4% | +4.1 points |

**3. The model ranks risky flights moderately well.** It was trained on flights up to March 30, 2026 and tested on the newer ones, reaching a ROC AUC of 0.70 (0.50 is guessing). Because delays rose so sharply, its percentages are likely too low for the newer flights.

## Run it

You need [Python 3.11 to 3.13](https://www.python.org/downloads/) and [Docker Desktop](https://www.docker.com/products/docker-desktop/) (open it before you start).

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
docker compose up -d               # starts PostgreSQL
python run.py demo                 # invented data, checks your setup
python run.py real --start 2025-04 --end 2026-06    # real data
streamlit run app.py               # opens the dashboard
python -m pytest                   # runs the tests
```

On Windows, use `python` instead of `python3`. To use your own PostgreSQL, copy `.env.example` to `.env` and edit it.

## How it works

```mermaid
flowchart LR
    A[Flight records] --> C[Clean in Python]
    B[SFO weather] --> C
    C --> D[(PostgreSQL)]
    D --> E[SQL analysis]
    D --> F[Delay model]
    E --> G[Streamlit dashboard]
    F --> G
```

## Database design

```mermaid
erDiagram
    airlines ||--o{ flights : operates
    airports ||--o{ flights : "is destination of"
    weather_observations ||..o{ flights : "matched by time"
    airlines { varchar airline_code PK
               text airline_name }
    airports { char airport_code PK
               text city }
    weather_observations { timestamptz observed_at PK
                           real visibility_mi
                           int ceiling_ft
                           real wind_kt
                           real temp_f
                           real precip_in }
    flights { bigint flight_id PK
              varchar airline_code FK
              char dest_code FK
              date flight_date
              int flight_number
              timestamptz scheduled_dep
              real dep_delay_min
              boolean cancelled
              int distance_mi }
```

The `flight_weather` view gives each flight the latest weather report from **at least one hour before** departure, so the model never sees the future. A small `pipeline_runs` table records whether the loaded data is real or demo.

## Choices worth knowing

- **Fog is compared with clear weather in the same hour.** Fog and delays both change through the day, so a raw comparison can mislead.
- **The model is tested on the newest flights.** A random split would let it learn from days it is tested on.
- **The deployed dashboard needs no database.** It reads small result files in `data/processed`.

## Limits

These are links, not proof of cause. The runway closure and the FAA limits began together, so their effects cannot be separated here, and the comparison uses only one earlier spring. "Low cloud or fog" can include heavy rain. The data covers domestic departures by larger US airlines only.

## Sources

Runway closure and FAA limits: [CBS San Francisco](https://www.cbsnews.com/sanfrancisco/news/san-francisco-international-airport-sfo-runway-construction-landing-rules-faa/), March 31, 2026.

[Bureau of Transportation Statistics](https://www.transtats.bts.gov/) on-time performance, and SFO weather reports from the [Iowa Environmental Mesonet](https://mesonet.agron.iastate.edu/request/download.phtml).