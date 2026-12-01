"""
scripts/run_visualization.py
Interactive 3D visualization for HSX:
- Toggles for heavy meshes (STL vessel, wall surface, port centroids)
- Scrubbable slider to inspect each port trace one at a time with live telemetry
- Zero lag / fast rendering

Usage:
    python scripts/run_visualization.py --latest
    python scripts/run_visualization.py --run-dir output/2026-11-24_qhs_0pct_run004
"""

from pathlib import Path
import sys
import argparse

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from magnetic_analysis.port_manager import PortManager
from magnetic_analysis.physical_model import PhysicalModel
from magnetic_analysis.visualizer import MachineVisualizer


def find_latest_run(output_root: Path) -> Path:
    runs = [p for p in output_root.iterdir() if p.is_dir() and (p / "manifest.json").exists()]
    if not runs:
        raise FileNotFoundError(f"No valid simulation runs found in {output_root}")
    return max(runs, key=lambda p: p.stat().st_mtime)


def parse_arguments():
    parser = argparse.ArgumentParser(description="HSX 3D Visualizer")
    parser.add_argument(
        "--run-dir",
        type=str,
        default=None,
        help="Path to an arbitrary completed run directory in output/",
    )
    parser.add_argument(
        "--latest",
        action="store_true",
        default=True,
        help="Visualize the most recent simulation run from output/",
    )
    return parser.parse_args()


def main():
    args = parse_arguments()

    print("==================================================")
    print("      LAUNCHING HSX 3D INTERACTIVE VISUALIZER     ")
    print("==================================================")

    # 1. Load Hardware Geometry
    ports_json = PROJECT_ROOT / "data" / "hsx_octant_ports.json"
    port_manager = PortManager.from_json(ports_json)

    stl_path = PROJECT_ROOT / "data" / "HSX_ASSEMBLY_RECONSTRUCTED.STL"
    wall_path = PROJECT_ROOT / "data" / "wall_3cm_from_plasma_full.txt"

    print("Loading 3D Meshes (Vessel STL and Wall Surface)...")
    phys_model = PhysicalModel(stl_path=stl_path, wall_path=wall_path)

    viz = MachineVisualizer(
        physical_model=phys_model,
        port_manager=port_manager,
        background_color="black",
    )

    # Add port centroids
    viz.add_ports(color="red", point_size=10, show_labels=True)

    # 2. Load Simulation Run for Inspection
    output_root = PROJECT_ROOT / "output"
    run_path = find_latest_run(output_root) if args.latest and not args.run_dir else Path(args.run_dir)
    print(f"Loading simulation run: {run_path.name}")

    viz.load_simulation_for_inspection(run_path)

    print("\nControls:")
    print("  - Drag the slider at the bottom to step through ports one-by-one")
    print("  - Click checkboxes on top-left to toggle Vessel STL, Wall, and Ports on/off")
    print("  - Left click + drag: Rotate | Right click + drag: Zoom")
    print("  - Press 'q' to exit.")

    viz.show(title=f"HSX 3D Viewer - Run: {run_path.name}")


if __name__ == "__main__":
    main()