"""Two independent loaders feed one vector-add kernel."""

from pathlib import Path

import allo
import allo.dataflow as df
import numpy as np
from allo.ir.types import Stream, int32


N = 4
FIFO_DEPTH = 2


@df.region()
def top(A: int32[N], B: int32[N], C: int32[N]):
    # Use one stream per element, as in vadd-1d, to retain array memory ports.
    a_stream: Stream[int32, FIFO_DEPTH][N]
    b_stream: Stream[int32, FIFO_DEPTH][N]
    result: Stream[int32, FIFO_DEPTH][N]

    @df.kernel(mapping=[1], args=[A])
    def load_a(local_A: int32[N]):
        with allo.meta_for(N) as i:
            a_stream[i].put(local_A[i])

    @df.kernel(mapping=[1], args=[B])
    def load_b(local_B: int32[N]):
        with allo.meta_for(N) as i:
            b_stream[i].put(local_B[i])

    @df.kernel(mapping=[1])
    def compute():
        with allo.meta_for(N) as i:
            a: int32 = a_stream[i].get()
            b: int32 = b_stream[i].get()
            result[i].put(a + b)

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
    b = np.array([4, -5, 0, -2], dtype=np.int32)
    return {
        "schema_version": 1,
        "top_function": "top",
        "call_signature": ["A", "B", "C"],
        "calls": [
            {
                "name": "two_loader",
                "reset_before": True,
                "arguments": {"A": a, "B": b, "C": np.full(N, -7, dtype=np.int32)},
                "expected": {"C": np.add(a, b, dtype=np.int32)},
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
    print("PASS: two_loader software simulation")


if __name__ == "__main__":
    run_workload()
