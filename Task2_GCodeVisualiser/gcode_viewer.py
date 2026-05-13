"""
G-Code Layer Visualiser
-----------------------
Parses a G-Code file and shows an interactive layer-by-layer viewer.

Usage:
    python gcode_viewer.py                  # opens file dialog
    python gcode_viewer.py Cone_G-Code.txt  # pass file directly

Libraries: tkinter (stdlib), matplotlib
Install matplotlib if needed:  pip install matplotlib
"""

import sys
import os
import re
import tkinter as tk
from tkinter import filedialog, ttk
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.patches import Polygon
from matplotlib.collections import PatchCollection
import matplotlib.colors as mcolors
import numpy as np


# 1. PARSER

def parse_gcode(filepath):
    """
    Extract layers from a G-Code file.

    Each layer is a dict:
        {
          'number': int,
          'z': float,
          'points': [(x, y), ...]   # ordered XY moves in this layer
        }

    Lines we care about:
        ;LAYER:n        → marks start of a new layer
        G1 Z<val>       → sets the Z height for current layer
        G1 X<x> Y<y>   → XY move (may also contain Z)
    """
    layers = []
    current_layer = None
    current_z = 0.0

    layer_pattern   = re.compile(r';\s*LAYER\s*:\s*(\d+)', re.IGNORECASE)
    z_pattern       = re.compile(r'Z([-+]?\d*\.?\d+)', re.IGNORECASE)
    xy_pattern      = re.compile(r'X([-+]?\d*\.?\d+)\s+Y([-+]?\d*\.?\d+)', re.IGNORECASE)

    try:
        with open(filepath, 'r', errors='replace') as fh:
            for raw_line in fh:
                line = raw_line.strip()
                if not line:
                    continue

                # --- layer marker ---
                m = layer_pattern.search(line)
                if m:
                    if current_layer is not None:
                        layers.append(current_layer)
                    current_layer = {
                        'number': int(m.group(1)),
                        'z': current_z,
                        'points': []
                    }
                    continue

                # Skip comment lines (but not layer markers, already handled)
                if line.startswith(';'):
                    continue

                # --- Z height ---
                zm = z_pattern.search(line)
                if zm:
                    current_z = float(zm.group(1))
                    if current_layer is not None:
                        current_layer['z'] = current_z

                # --- XY coordinates ---
                xym = xy_pattern.search(line)
                if xym and current_layer is not None:
                    x = float(xym.group(1))
                    y = float(xym.group(2))
                    current_layer['points'].append((x, y))

        # don't forget the last layer
        if current_layer is not None:
            layers.append(current_layer)

    except FileNotFoundError:
        print(f"Error: file not found — {filepath}")
        sys.exit(1)

    return layers


def summarise(layers):
    print(f"\n=== G-Code Summary ===")
    print(f"Total layers  : {len(layers)}")
    z_vals = [l['z'] for l in layers]
    unique_z = sorted(set(z_vals))
    print(f"Unique Z vals : {unique_z}")
    print("======================\n")



# 2. COLOUR HELPER


def layer_colour(idx, total):
    """Return an RGBA colour that transitions from blue→green→yellow→red."""
    cmap = plt.get_cmap('plasma')
    t = idx / max(total - 1, 1)
    return cmap(t)


# 3. GUI


class GCodeViewer(tk.Tk):

    def __init__(self, layers):
        super().__init__()
        self.title("G-Code Layer Viewer")
        self.configure(bg="#12161e")
        self.resizable(True, True)

        self.layers = layers
        self.total  = len(layers)
        self.current_idx = 0   # 0-based index

        self._build_ui()
        self._draw(self.current_idx)

    #  UI construction

    def _build_ui(self):
        # Matplotlib figure
        self.fig, self.ax = plt.subplots(figsize=(6, 6))
        self.fig.patch.set_facecolor('#12161e')
        self.ax.set_facecolor('#1a1f2e')

        self.canvas = FigureCanvasTkAgg(self.fig, master=self)
        self.canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=12, pady=(12, 4))

        # Controls frame
        ctrl = tk.Frame(self, bg="#12161e")
        ctrl.pack(side=tk.BOTTOM, fill=tk.X, padx=12, pady=10)

        btn_cfg = dict(bg="#1f2435", fg="#e2e8f0", relief=tk.FLAT,
                       font=("Courier", 11, "bold"), padx=14, pady=6, cursor="hand2",
                       activebackground="#2a3045", activeforeground="#ffffff")

        self.prev_btn = tk.Button(ctrl, text="◀  Prev", command=self._prev, **btn_cfg)
        self.prev_btn.pack(side=tk.LEFT, padx=(0, 6))

        self.next_btn = tk.Button(ctrl, text="Next  ▶", command=self._next, **btn_cfg)
        self.next_btn.pack(side=tk.LEFT, padx=(0, 12))

        # Slider
        self.slider_var = tk.IntVar(value=0)
        self.slider = ttk.Scale(
            ctrl, from_=0, to=self.total - 1,
            orient=tk.HORIZONTAL, variable=self.slider_var,
            command=self._on_slider
        )
        self.slider.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # Info label
        self.info_var = tk.StringVar()
        info_lbl = tk.Label(ctrl, textvariable=self.info_var,
                            bg="#12161e", fg="#4f9eff",
                            font=("Courier", 10))
        info_lbl.pack(side=tk.RIGHT, padx=(10, 0))

        # Keyboard bindings
        self.bind("<Left>",  lambda e: self._prev())
        self.bind("<Right>", lambda e: self._next())
        self.bind("<Home>",  lambda e: self._go(0))
        self.bind("<End>",   lambda e: self._go(self.total - 1))

    # Drawing

    def _draw(self, up_to_idx):
        """Redraw cumulative view showing layers 0 .. up_to_idx."""
        self.ax.clear()
        self.ax.set_facecolor('#1a1f2e')
        self.ax.set_aspect('equal')
        self.ax.tick_params(colors='#4a5568')
        for spine in self.ax.spines.values():
            spine.set_edgecolor('#2a3045')

        # Draw each layer up to current
        for i in range(up_to_idx + 1):
            layer = self.layers[i]
            pts = layer['points']
            if len(pts) < 2:
                continue

            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]

            alpha = 0.35 if i < up_to_idx else 1.0
            colour = layer_colour(i, self.total)

            # Draw the path
            self.ax.plot(xs + [xs[0]], ys + [ys[0]],
                         color=colour, linewidth=1.2, alpha=alpha, zorder=i)

            # Fill the polygon for the topmost (current) layer
            if i == up_to_idx and len(pts) >= 3:
                poly_pts = np.array(pts)
                poly = Polygon(poly_pts, closed=True)
                pc = PatchCollection([poly], alpha=0.18,
                                     facecolor=colour, edgecolor='none')
                self.ax.add_collection(pc)

        layer = self.layers[up_to_idx]
        self.ax.set_title(
            f"Layer {layer['number']}  |  Z = {layer['z']:.2f} mm  "
            f"({up_to_idx + 1} / {self.total})",
            color='#e2e8f0', fontsize=11, pad=10
        )
        self.ax.set_xlabel("X (mm)", color='#4a5568', fontsize=9)
        self.ax.set_ylabel("Y (mm)", color='#4a5568', fontsize=9)
        self.ax.grid(True, color='#2a3045', linewidth=0.5, linestyle='--')

        self.canvas.draw()

        # Update info label & slider
        self.info_var.set(f"Layer {layer['number']}   Z={layer['z']:.2f}mm")
        self.slider_var.set(up_to_idx)

        # Button states
        self.prev_btn.config(state=tk.NORMAL if up_to_idx > 0 else tk.DISABLED)
        self.next_btn.config(state=tk.NORMAL if up_to_idx < self.total - 1 else tk.DISABLED)

    # ---- Navigation ----

    def _go(self, idx):
        idx = max(0, min(self.total - 1, idx))
        self.current_idx = idx
        self._draw(idx)

    def _prev(self):
        self._go(self.current_idx - 1)

    def _next(self):
        self._go(self.current_idx + 1)

    def _on_slider(self, val):
        idx = int(float(val))
        if idx != self.current_idx:
            self.current_idx = idx
            self._draw(idx)


# 4. ENTRY POINT

def main():
    # Determine file path
    if len(sys.argv) > 1:
        filepath = sys.argv[1]
    else:
        # Simple file picker before the main window opens
        root = tk.Tk()
        root.withdraw()
        filepath = filedialog.askopenfilename(
            title="Select G-Code file",
            filetypes=[("G-Code / Text files", "*.gcode *.txt *.nc"), ("All files", "*.*")]
        )
        root.destroy()
        if not filepath:
            print("No file selected.")
            return

    # Parse
    layers = parse_gcode(filepath)
    if not layers:
        print("No layers found in the file.")
        return

    summarise(layers)

    # Launch viewer
    app = GCodeViewer(layers)
    app.mainloop()


if __name__ == "__main__":
    main()