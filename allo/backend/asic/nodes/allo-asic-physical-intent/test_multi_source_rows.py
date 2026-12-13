"""Check row placement for a pipeline with two independent sources."""

from grid_macro_placement import optimize_macro_placement


ROWS = (("load_a", "load_b"), ("compute",), ("write_output",))
CONNECTIONS = (("load_a", "compute"), ("load_b", "compute"), ("compute", "write_output"))
GAP = 5


def make_macros():
    return [
        dict(name=name, pid=(lane,), width=30, height=20)
        for row in ROWS
        for lane, name in enumerate(row)
    ]


def stream_edges(connections, confirmed=True):
    return [
        dict(left=producer, right=consumer, weight=32, direction=None, producer_to_consumer=confirmed)
        for producer, consumer in connections
    ]


def place_multi_source(*, use_row_rule):
    edges = stream_edges(CONNECTIONS, confirmed=use_row_rule)
    return optimize_macro_placement(make_macros(), edges, GAP, GAP)


def test_two_sources_share_first_row():
    placements, metrics = place_multi_source(use_row_rule=True)
    assert metrics["algorithm"] == "feed_forward_rows"
    by_name = {item["name"]: item for item in placements}
    a, b = by_name["load_a"], by_name["load_b"]
    compute, output = by_name["compute"], by_name["write_output"]
    assert a["y"] == b["y"]
    assert a["x"] + a["width"] + GAP <= b["x"]
    assert compute["y"] + compute["height"] + GAP <= a["y"]
    assert output["y"] + output["height"] + GAP <= compute["y"]


def test_multi_source_baseline():
    _, metrics = place_multi_source(use_row_rule=False)
    assert metrics["algorithm"] == "multiresolution_stream_grid"


DISCONNECTED_PIPELINES = (("a_load", "a_compute", "a_store"), ("b_load", "b_store"))
DISCONNECTED_CONNECTIONS = tuple(
    (producer, consumer)
    for pipeline in DISCONNECTED_PIPELINES
    for producer, consumer in zip(pipeline, pipeline[1:])
)


def make_disconnected_macros():
    return [
        dict(name=name, pid=(0,), width=30, height=20)
        for pipeline in DISCONNECTED_PIPELINES
        for name in pipeline
    ]


def place_disconnected_pipelines(*, use_row_rule):
    edges = stream_edges(DISCONNECTED_CONNECTIONS, confirmed=use_row_rule)
    return optimize_macro_placement(make_disconnected_macros(), edges, GAP, GAP)


def test_disconnected_pipelines_stay_side_by_side():
    placements, metrics = place_disconnected_pipelines(use_row_rule=True)
    assert metrics["algorithm"] == "feed_forward_rows"
    by_name = {item["name"]: item for item in placements}
    left, right = ([by_name[name] for name in pipeline] for pipeline in DISCONNECTED_PIPELINES)
    for group in (left, right):
        for upper, lower in zip(group, group[1:]):
            assert upper["y"] >= lower["y"] + lower["height"] + GAP
    assert max(item["x"] + item["width"] for item in left) + GAP <= min(item["x"] for item in right)
    _, baseline = place_disconnected_pipelines(use_row_rule=False)
    assert baseline["algorithm"] == "multiresolution_stream_grid"


def test_mixed_cyclic_and_feed_forward_groups_use_existing_placer():
    edges = stream_edges((*DISCONNECTED_CONNECTIONS, ("b_store", "b_load")))
    _, metrics = optimize_macro_placement(make_disconnected_macros(), edges, GAP, GAP)
    assert metrics["algorithm"] == "multiresolution_stream_grid"


def test_connected_cycle_uses_existing_placer():
    edges = stream_edges((*CONNECTIONS, ("compute", "load_a")))
    _, metrics = optimize_macro_placement(make_macros(), edges, GAP, GAP)
    assert metrics["algorithm"] == "multiresolution_stream_grid"


if __name__ == "__main__":
    test_two_sources_share_first_row()
    test_multi_source_baseline()
    test_disconnected_pipelines_stay_side_by_side()
    test_mixed_cyclic_and_feed_forward_groups_use_existing_placer()
    test_connected_cycle_uses_existing_placer()
    print("PASS: two-source rows, side-by-side pipelines, baseline, and cycle fallback")
