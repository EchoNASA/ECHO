import argparse


def main(argv=None):
    """`python -m orion <command>`. Commands register themselves here (the NISAR group is added in Phase 1 Task 8).
    Each handler returns a failure count; any failure makes the process exit non-zero."""
    p = argparse.ArgumentParser(prog="orion")
    sub = p.add_subparsers(dest="command", metavar="command", required=True)  # noqa: F841 — Phase 1 Task 8 registers `nisar` on it
    a = p.parse_args(argv)
    fails = a.func(a)
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
