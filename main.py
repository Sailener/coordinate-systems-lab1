"""Запуск: python main.py [all|demo|benchmark]."""

import argparse

from benchmark import run_benchmark
from demo import run_demo


def main():
    parser = argparse.ArgumentParser(description="Laboratory 1: coordinate system models")
    parser.add_argument("command", nargs="?", choices=("all", "demo", "benchmark"), default="all")
    parser.add_argument("--pairs", type=int, default=100_000)
    parser.add_argument("--repeats", type=int, default=7)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--output", default="results")
    args = parser.parse_args()
    if args.command in ("all", "benchmark"):
        if args.pairs < 100_000 or args.repeats < 5:
            parser.error("--pairs must be >= 100000; --repeats must be >= 5")
    if args.command in ("all", "demo"):
        run_demo()
    if args.command in ("all", "benchmark"):
        run_benchmark(args.pairs, args.repeats, args.seed, args.output)


if __name__ == "__main__":
    main()
