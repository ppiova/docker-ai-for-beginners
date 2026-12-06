#!/usr/bin/env python3
"""Estimate Docker Cloud Sandboxes compute cost.

Prices are the launch prices published by Docker (September 2026).
Always check the current pricing before relying on these numbers:
https://www.docker.com/blog/introducing-cloud-sandboxes-start-on-your-laptop-finish-in-the-cloud/

Compute is metered per second. Stopped sandboxes, volumes and egress are not
charged. Model-provider (LLM) usage is billed separately by your provider.

Examples:
    python3 cost.py                       # price table + what $250 buys
    python3 cost.py --size medium --hours 3
    python3 cost.py --size small --hours 2 --sandboxes 5
"""

import argparse

# size -> (vCPUs, memory GiB, USD per hour)
SIZES = {
    "micro": (1, 2, 0.07),
    "small": (2, 4, 0.14),   # default size
    "medium": (4, 8, 0.28),
    "large": (8, 16, 0.56),
    "xl": (16, 32, 1.12),
}

PROMO_CREDIT_USD = 250


def print_table() -> None:
    print(f"{'size':<8}{'vCPU':>5}{'RAM':>8}{'$/hour':>9}{'hours for $250':>17}")
    for name, (cpu, mem, price) in SIZES.items():
        hours = PROMO_CREDIT_USD / price
        print(f"{name:<8}{cpu:>5}{mem:>6}GiB{price:>9.2f}{hours:>17,.0f}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--size", choices=SIZES, help="sandbox size")
    parser.add_argument("--hours", type=float, help="running hours per sandbox")
    parser.add_argument("--sandboxes", type=int, default=1, help="number of sandboxes")
    args = parser.parse_args()

    if not args.size or args.hours is None:
        print_table()
        return

    cpu, mem, price = SIZES[args.size]
    total = price * args.hours * args.sandboxes
    print(
        f"{args.sandboxes} x {args.size} ({cpu} vCPU, {mem} GiB) "
        f"for {args.hours:g} h = ${total:,.2f}"
    )
    print(f"That's {total / PROMO_CREDIT_USD:.1%} of the ${PROMO_CREDIT_USD} promo credit.")


if __name__ == "__main__":
    main()
