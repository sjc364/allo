"""Exercise feed-forward row placement with branches of unequal depth."""

from grid_macro_placement import optimize_macro_placement


ROWS = [
    ("read_input",),
    ("fast_transform", "slow_transform"),
    ("filter",),
    ("merge",),
    ("write_output",),
]
CONNECTIONS = [
    ("read_input", "fast_transform"),
    ("read_input", "slow_transform"),
    ("slow_transform", "filter"),
    ("fast_transform", "merge"),
    ("filter", "merge"),
    ("merge", "write_output"),
]
GAP = 5


def place_split_and_merge(*, use_row_rule):
    macros = [
        {"name": name, "pid": (lane,), "width": 30, "height": 20}
        for row in ROWS
        for lane, name in enumerate(row)
    ]
    edges = [
        {
            "left": producer,
            "right": consumer,
            "weight": 32,
            "direction": None,
            "producer_to_consumer": use_row_rule,
        }
        for producer, consumer in CONNECTIONS
    ]

    return optimize_macro_placement(macros, edges, GAP, GAP)


def test_split_and_merge():
    placements, metrics = place_split_and_merge(use_row_rule=True)
    assert metrics["algorithm"] == "feed_forward_rows"

    by_name = {macro["name"]: macro for macro in placements}
    previous_y = float("inf")
    for row in ROWS:
        members = [by_name[name] for name in row]
        row_y = members[0]["y"]
        assert all(member["y"] == row_y for member in members), row
        assert row_y + max(member["height"] for member in members) + GAP <= previous_y, row
        for left, right in zip(members, members[1:]):
            assert left["x"] + left["width"] + GAP <= right["x"], row
        previous_y = row_y


def test_split_and_merge_baseline():
    baseline, metrics = place_split_and_merge(use_row_rule=False)
    assert metrics["algorithm"] == "multiresolution_stream_grid"
    ordered, _ = place_split_and_merge(use_row_rule=True)
    baseline_xy = {item["name"]: (item["x"], item["y"]) for item in baseline}
    ordered_xy = {item["name"]: (item["x"], item["y"]) for item in ordered}
    assert baseline_xy != ordered_xy


if __name__ == "__main__":
    test_split_and_merge()
    test_split_and_merge_baseline()
    print("PASS: the row rule preserved five ordered rows and differed from the baseline")
