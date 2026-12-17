"""Run the whole project.

python run.py demo                              invented data, works offline
python run.py real                              real data, July 2025 to June 2026
python run.py real --start 2025-01 --end 2025-12
"""
import argparse

from sqlalchemy.exc import OperationalError

from pipeline.analyze import analyze
from pipeline.config import DEMO, RAW, engine
from pipeline.demo import make_demo
from pipeline.download import download
from pipeline.load import load
from pipeline.model import train


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("source", choices=["demo", "real"])
    p.add_argument("--start", default="2025-07", help="first month, such as 2025-07")
    p.add_argument("--end", default="2026-06", help="last month, such as 2026-06")
    a = p.parse_args()
    eng = engine()
    try:
        eng.connect().close()
    except OperationalError:
        raise SystemExit("Cannot reach PostgreSQL. Start it with: docker compose up -d\n"
                         "If you use your own PostgreSQL, check DATABASE_URL in .env")
    print("1/4 Get data")
    if a.source == "demo":
        make_demo()
    else:
        download(a.start, a.end)
    print("2/4 Build database")
    load(DEMO if a.source == "demo" else RAW, a.source, eng)
    print("3/4 Answer questions in SQL")
    analyze(eng)
    print("4/4 Train models")
    train(eng)
    print("Done. Open the dashboard with: streamlit run app.py")


if __name__ == "__main__":
    main()
