# HSX WISP Gauges

This code is designed to coordinate with FLARE and/or FIREFLY from the EMC3-EIRENE program. The code will allow the user to initialize a PortManager object that can have any and/or all of the ports from the Helically Symmetric eXperiment (HSX) for analysis in relation to a user defined magnetic field configuration (e.g. quasi-helically symmetric (QHS)).

The primary analysis will be focused on calculating strikelines/strikepoints. However, the goal of this code is flexibility, such that additional features can be added for an expanded analysis toolkit in relation to HSX.

The code does require access to EMC3-EIRENE's helper codes known as FLARE, MOOSE, and FIREFLY, therefore limiting use.

The code is currently in the process of development and has not been tested or error-checked.

## Current Project Status

- [ ] Implementation of v1 of class/object structure for code background processes
  - [ ] MagneticModel class
    - [x] Object Attribute design
    - [x] Methods
    - [x] Loading and unloading of memory handling
    - [ ] Biot-Savart magnetic field inputs
    - [ ] VMEC file inputs - Leave until later (currently not possible)
  - [x] PortManager class
  - [x] Port class
  - [X] PhysicalModel class
    - [X] the actual code
    - [x] datafiles needed
  - [x] Result class - Removing 
- [ ] Implementation of helper/util features necessary for code
  - [X] geometry.py - handles complex geometrically related calculations (like transformations)
  - [X] io.py - handles input and output of data
  - [ ] cache.py - handles development of a cache to allow fast re-calculations of necessary data to increase efficiency
  - [ ] visualizer.py - handles visualization via pyvista
  - [X] plotting.py - handles 2D plotting
  - [X] process.py - initializes processes for FLARE calculations to prevent full code crashing when FLARE fails.
- [X] Testing of class structure
- [X] Design and testing of example scripts
- [ ] Implementation of features not currently available with FLARE (i.e. VMEC file input handling)
- [ ] Implementation of FIREFLY instead of FLARE

### Goals as of December 1, 2026

- [ ] Construct 3D visualization tool with pyVISTA
- [ ] Continue to add possible plotting tools to plotting.py
- [ ] implement cache.py feature to speed up plotting/visualization after majority of data has been collected
- [ ] Create examples scripts for various processes