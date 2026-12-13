"""A stream splits into two branches of unequal depth and rejoins."""

from pathlib import Path

import allo
import allo.dataflow as df
import numpy as np
from allo.ir.types import Stream, int32


N = 4
FIFO_DEPTH = 2


@df.region()
def top(A: int32[N], C: int32[N]):
    # Static stream indices preserve the external array memory interfaces.
    fast_input: Stream[int32, FIFO_DEPTH][N]
    slow_input: Stream[int32, FIFO_DEPTH][N]
    fast_result: Stream[int32, FIFO_DEPTH][N]
    slow_result: Stream[int32, FIFO_DEPTH][N]
    filtered: Stream[int32, FIFO_DEPTH][N]
    result: Stream[int32, FIFO_DEPTH][N]

    @df.kernel(mapping=[1], args=[A])
    def read_input(local_A: int32[N]):
        with allo.meta_for(N) as i:
            fast_input[i].put(local_A[i])
            slow_input[i].put(local_A[i])

    @df.kernel(mapping=[1])
    def fast_transform():
        with allo.meta_for(N) as i:
            value: int32 = fast_input[i].get()
            fast_result[i].put(value + 1)

    @df.kernel(mapping=[1])
    def slow_transform():
        with allo.meta_for(N) as i:
            value: int32 = slow_input[i].get()
            slow_result[i].put(value * 2)

    @df.kernel(mapping=[1])
    def filter():
        with allo.meta_for(N) as i:
            value: int32 = slow_result[i].get()
            if value < 0:
                value = 0
            filtered[i].put(value)

    @df.kernel(mapping=[1])
    def merge():
        with allo.meta_for(N) as i:
            fast: int32 = fast_result[i].get()
            slow: int32 = filtered[i].get()
            result[i].put(fast + slow)

    @df.kernel(mapping=[1], args=[C])
    def write_output(local_C: int32[N]):
        with allo.meta_for(N) as i:
            local_C[i] = result[i].get()


def build(project, target, mode, configs):
    """Generate hardware for the ASIC compilation node."""
    module = df.build(
        top,
        target=target,
        mode=mode,
        project=Path(project).resolve(),
        wrap_io=False,
        configs=configs,
    )
    module()


def testbench_workload():
    """Provide a deterministic transaction for RTL simulation."""
    a = np.array([-3, 0, 2, 9], dtype=np.int32)
    return {
        "schema_version": 1,
        "top_function": "top",
        "call_signature": ["A", "C"],
        "calls": [
            {
                "name": "split_and_merge",
                "reset_before": True,
                "arguments": {"A": a, "C": np.full(N, -7, dtype=np.int32)},
                "expected": {"C": a + 1 + np.maximum(2 * a, 0)},
                "comparison": {"C": {"mode": "bit_exact"}},
            }
        ],
        "default_timeout_cycles": 10_000,
    }


def run_workload():
    """Check the same transaction in the Allo software simulator."""
    workload = testbench_workload()
    transaction = workload["calls"][0]
    arguments = transaction["arguments"]
    simulator = df.build(top, target="simulator")
    simulator(*(arguments[name] for name in workload["call_signature"]))
    np.testing.assert_array_equal(arguments["C"], transaction["expected"]["C"])
    print("PASS: split_and_merge software simulation")


if __name__ == "__main__":
    run_workload()
