# Two-loader vector addition

Two loaders stream signed 32-bit vectors independently. A single compute
kernel adds the corresponding elements and passes each result to the writer.

## Reproduce

Use the [vadd-1d environment setup](../vadd-1d/README.md), including the
Allo Python environment and the site's licensed EDA tools for the ASIC build.
Run these commands from the repository root after setting up the environment.

```bash
repo_root=$(pwd)
design_dir="$repo_root/allo/backend/asic/designs/two-loader"
source "$ALLO_SETUP_SCRIPT"
"$ALLO_PYTHON" "$design_dir/allo_design.py"

build_dir=$(mktemp -d)
cd "$build_dir"
mflowgen run --design "$design_dir/construct-commercial.py"
make allo-asic-physical-intent
```

The Python command checks the deterministic workload in the software simulator.
The physical-intent target also builds the upstream dependencies. Use
`make commercial-full-chip-pnr` to continue through full-chip place and
route. Inspect the saved Innovus checkpoint under
`*-commercial-full-chip-pnr/outputs/design.checkpoint/`.

With the feed-forward row rule enabled, the physical-intent output should
report `feed_forward_rows` and place these kernel stages from top to bottom.

1. `load_a` and `load_b`
2. `compute`
3. `write_output`
