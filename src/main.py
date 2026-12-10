import argparse
import json
from pathlib import Path

from .analysis import run_domain


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("resultados"))
    args = parser.parse_args()
    data = Path(__file__).resolve().parents[1] / "data"
    results = {domain: run_domain(data / domain) for domain in ("MatOnto", "OBI")}
    args.out.mkdir(parents=True, exist_ok=True)
    for domain, result in results.items():
        path = args.out / f"{domain}.json"
        path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(path)


if __name__ == "__main__":
    main()
