import argparse
from .core import run


def main() -> None:
    p = argparse.ArgumentParser(prog="ledger")
    p.add_argument("--input", required=True, help="folder containing broker files")
    p.add_argument("--out", required=True, help="output folder")
    args = p.parse_args()
    run(args.input, args.out)


if __name__ == "__main__":
    main()