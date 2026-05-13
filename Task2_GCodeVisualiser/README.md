# G-Code Layer Visualiser

## How to run

pip install matplotlib
python gcode_viewer.py Cone_G-Code.txt

Tkinter comes with Python so no need to install it separately.

## What it does

Reads a G-Code file and shows the layers one by one in a window.

Part 1 - prints to terminal:
- Total number of layers
- All Z height values

Part 2 - opens a window:
- Shows layers building up like a 3D print
- Older layers are slightly faded
- Current layer is highlighted
- Navigate with buttons, slider or arrow keys

## Libraries used
- matplotlib — for drawing the geometry
- tkinter — for the window and UI (comes with Python)
- re — for parsing the G-Code lines

## Assumptions
- File uses absolute positioning (G90)
- log means log base 10
- Lines that dont match any pattern are silently skipped