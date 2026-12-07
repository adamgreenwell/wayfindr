#!/usr/bin/env python3
"""Separate M06's fault and clean operator requests across minute buckets."""

import argparse
import time


WINDOW_NS = 61_000_000_000


def pace(start_ns: int, clock=time.monotonic_ns, sleep=time.sleep) -> None:
    now_ns = clock()
    if start_ns < 0 or start_ns > now_ns:
        raise ValueError('invalid fault Start completion time')
    deadline_ns = start_ns + WINDOW_NS
    while now_ns < deadline_ns:
        sleep((deadline_ns - now_ns) / 1_000_000_000)
        now_ns = clock()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('fault_start_finished_ns', type=int)
    args = parser.parse_args()
    pace(args.fault_start_finished_ns)
