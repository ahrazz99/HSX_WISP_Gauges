"""
src/magnetic_analysis/visualizer.py
Interactive 3D visualizer for HSX with:
- Top-Right: Layer toggles (Vessel STL, Wall Surface, Ports)
- Top-Left: Clickable on-screen port selector list (no clunky slider)
- Bottom-Left: Real-time telemetry overlay
- Hotkeys: 'N' for next port, 'P' for previous port
"""

from pathlib import Path
from typing import Optional, Union, List, Dict
import numpy as np
import pyvista as pv

from magnetic_analysis.physical_model import PhysicalModel
from magnetic_analysis.port_manager import PortManager


class MachineVisualizer:
    def __init__(
        self,
        physical_model: Optional[PhysicalModel] = None,
        port_manager: Optional[PortManager] = None,
        background_color: str = "black",
        window_size: tuple = (1400, 850),
    ):
        self.physical_model = physical_model
        self.port_manager = port_manager
        self.window_size = window_size
        self.plotter = pv.Plotter(window_size=window_size)
        self.plotter.background_color = background_color

        # Actor references
        self.actors = {
            "vessel": None,
            "wall": None,
            "ports": None,
            "labels": None,
            "active_trace": None,
            "active_strike": None,
            "active_tip": None,
        }

        self._sim_traces: List[Dict] = []
        self._current_idx = 0
        self._port_buttons = []
        self._telemetry_actor = None

        # Auto-load geometry
        if self.physical_model:
            if self.physical_model.mesh is not None:
                self.add_vessel_mesh()
            if self.physical_model.wall_surface is not None:
                self.add_wall_surface()

    def add_vessel_mesh(self, color: str = "spring_green", opacity: float = 0.15) -> None:
        if self.physical_model and self.physical_model.mesh is not None:
            self.actors["vessel"] = self.plotter.add_mesh(
                self.physical_model.mesh, color=color, opacity=opacity, label="Vessel STL"
            )

    def add_wall_surface(self, color: str = "purple", opacity: float = 0.35) -> None:
        if self.physical_model and self.physical_model.wall_surface is not None:
            self.actors["wall"] = self.plotter.add_mesh(
                self.physical_model.wall_surface, color=color, opacity=opacity, label="Wall Surface"
            )

    def add_ports(
        self,
        port_names: Optional[List[str]] = None,
        color: str = "red",
        point_size: float = 10.0,
        show_labels: bool = True,
    ) -> None:
        if not self.port_manager:
            return

        names = port_names if port_names else self.port_manager.list_ports()
        points = [self.port_manager.get_port(n).position for n in names]
        pts_array = np.array(points)

        self.actors["ports"] = self.plotter.add_points(
            pts_array, color=color, point_size=point_size, render_points_as_spheres=True
        )

        if show_labels:
            self.actors["labels"] = self.plotter.add_point_labels(
                pts_array, names, font_size=8, text_color="cyan", point_color=color, always_visible=False
            )

    # =========================================================================
    # Simulation Data & Port Selection Menu
    # =========================================================================

    def load_simulation_for_inspection(self, run_directory: Union[str, Path]) -> None:
        """Loads simulation data and populates the on-screen port selector list."""
        from util.io import load_simulation

        manifest, datasets = load_simulation(run_directory)
        port_names = [p.decode("utf-8") if isinstance(p, bytes) else str(p) for p in datasets.get("port_names", [])]
        b_mags = datasets.get("b_magnitudes", [])
        l_conns = datasets.get("connection_lengths_m", [])
        closest_strikes = [p.decode("utf-8") if isinstance(p, bytes) else str(p) for p in datasets.get("closest_strike_port", [])]
        closest_mids = [p.decode("utf-8") if isinstance(p, bytes) else str(p) for p in datasets.get("closest_mid_port", [])]
        tip_coords = datasets.get("probe_tip_coords", [])
        strike_coords = datasets.get("forward_strike_coords", [])

        self._sim_traces.clear()
        for i, name in enumerate(port_names):
            tip = tip_coords[i] if i < len(tip_coords) else None
            strike = strike_coords[i] if i < len(strike_coords) else None

            # Filter real strikes (must differ from probe tip)
            real_strike = None
            if strike is not None and tip is not None:
                if np.linalg.norm(strike - tip) > 0.05 and np.linalg.norm(strike) > 0.1:
                    real_strike = strike

            traj = datasets.get("sample_trace") if i == 0 else None

            self._sim_traces.append({
                "name": name,
                "b_mag": float(b_mags[i]) if i < len(b_mags) else 0.0,
                "l_conn": float(l_conns[i]) if i < len(l_conns) else 0.0,
                "near_strike": closest_strikes[i] if i < len(closest_strikes) else "N/A",
                "near_mid": closest_mids[i] if i < len(closest_mids) else "N/A",
                "strike_pt": real_strike,
                "tip_coord": tip,
                "trajectory": traj,
            })

        if self._sim_traces:
            self._setup_port_menu()
            self._select_port(0)

    def _setup_port_menu(self) -> None:
        """Builds a clickable vertical list of port names in the top-left."""
        # Header
        self.plotter.add_text("Target Ports (Click to View):", position=(15, self.window_size[1] - 30), font_size=9, color="yellow")

        # Create clickable button for each port
        start_y = self.window_size[1] - 65
        for i, trace in enumerate(self._sim_traces[:12]):  # Display up to 12 ports in menu
            y_pos = start_y - (i * 28)

            def make_callback(idx):
                return lambda state: self._select_port(idx)

            # Button + Label
            self.plotter.add_checkbox_button_widget(
                make_callback(i),
                value=(i == 0),
                position=(15, y_pos),
                size=20,
                color_on="cyan",
                color_off="darkgray",
            )
            self.plotter.add_text(
                f"{trace['name']}", position=(42, y_pos + 1), font_size=9, color="white"
            )

        # Keyboard hotkeys: N (Next), P (Previous)
        self.plotter.add_key_event("n", self._next_port)
        self.plotter.add_key_event("N", self._next_port)
        self.plotter.add_key_event("p", self._prev_port)
        self.plotter.add_key_event("P", self._prev_port)

    def _select_port(self, idx: int) -> None:
        """Selects a port by index, updates telemetry, and renders its fieldline."""
        if not self._sim_traces:
            return
        self._current_idx = max(0, min(idx, len(self._sim_traces) - 1))
        record = self._sim_traces[self._current_idx]
        
        # 1. Update Telemetry text at bottom-left using unique name
        info = (
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"  Port: {record['name']}\n"
            f"  |B|: {record['b_mag']:.4f} T\n"
            f"  Connection Length: {record['l_conn']:.3f} m\n"
            f"  Nearest Strike: {record['near_strike']}\n"
            f"  Nearest Midpoint: {record['near_mid']}\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"  [N] Next Port | [P] Prev Port"
        )
        self.plotter.add_text(
            info,
            name="telemetry_box",
            position=(15, 20),
            font_size=10,
            color="white",
        )

        # 2. Update Strike Point (only if real strike occurred)
        if self.actors["active_strike"] is not None:
            self.plotter.remove_actor(self.actors["active_strike"])
            self.actors["active_strike"] = None

        if record["strike_pt"] is not None:
            self.actors["active_strike"] = self.plotter.add_points(
                record["strike_pt"].reshape(1, 3),
                color="crimson",
                point_size=16.0,
                render_points_as_spheres=True,
                label="Strike Point",
            )

        # 3. Update Probe Tip Marker
        if self.actors["active_tip"] is not None:
            self.plotter.remove_actor(self.actors["active_tip"])
            self.actors["active_tip"] = None

        if record["tip_coord"] is not None:
            self.actors["active_tip"] = self.plotter.add_points(
                record["tip_coord"].reshape(1, 3),
                color="yellow",
                point_size=14.0,
                render_points_as_spheres=True,
                label="Probe Tip",
            )

        # 4. Update Fieldline Trajectory
        if self.actors["active_trace"] is not None:
            self.plotter.remove_actor(self.actors["active_trace"])
            self.actors["active_trace"] = None

        if record["trajectory"] is not None:
            pts = np.asarray(record["trajectory"])
            if pts.shape[0] == 3 and pts.shape[1] != 3:
                pts = pts.T
            line_mesh = pv.lines_from_points(pts).tube(radius=0.0035)
            self.actors["active_trace"] = self.plotter.add_mesh(
                line_mesh, color="gold", label="Fieldline"
            )

    def _next_port(self) -> None:
        self._select_port(self._current_idx + 1)

    def _prev_port(self) -> None:
        self._select_port(self._current_idx - 1)

    # =========================================================================
    # Top-Right Layer Toggles
    # =========================================================================

    def add_layer_checkboxes(self) -> None:
        """Pins layer toggles cleanly to the TOP-RIGHT corner of the window."""
        top_y = self.window_size[1] - 35
        right_x = self.window_size[0] - 160

        self.plotter.add_text("Layers:", position=(right_x, top_y + 8), font_size=9, color="yellow")

        # Vessel STL Toggle
        def toggle_vessel(flag):
            if self.actors["vessel"]:
                self.actors["vessel"].SetVisibility(flag)

        self.plotter.add_checkbox_button_widget(
            toggle_vessel, value=True, position=(right_x, top_y - 25), size=20, color_on="spring_green", color_off="darkgray"
        )
        self.plotter.add_text("Vessel STL", position=(right_x + 28, top_y - 24), font_size=8, color="spring_green")

        # Wall Surface Toggle
        def toggle_wall(flag):
            if self.actors["wall"]:
                self.actors["wall"].SetVisibility(flag)

        self.plotter.add_checkbox_button_widget(
            toggle_wall, value=True, position=(right_x, top_y - 55), size=20, color_on="purple", color_off="darkgray"
        )
        self.plotter.add_text("Wall Surface", position=(right_x + 28, top_y - 54), font_size=8, color="purple")

        # Port Centroids Toggle
        def toggle_ports(flag):
            if self.actors["ports"]:
                self.actors["ports"].SetVisibility(flag)
            if self.actors["labels"]:
                self.actors["labels"].SetVisibility(flag)

        self.plotter.add_checkbox_button_widget(
            toggle_ports, value=True, position=(right_x, top_y - 85), size=20, color_on="red", color_off="darkgray"
        )
        self.plotter.add_text("Port Centroids", position=(right_x + 28, top_y - 84), font_size=8, color="red")

    def show(self, title: str = "HSX 3D Visualizer") -> None:
        self.add_layer_checkboxes()
        self.plotter.show_axes()
        self.plotter.show(title=title)