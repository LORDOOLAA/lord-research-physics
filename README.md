# lord-research-physics

Twenty-five agent skills for a physical-sciences project, on top of the 128-skill research pipeline: astronomy data, quantum circuits, materials and thermodynamics, fluid and particle measurement, simulation, and the lab hardware to design and order.

It is for a physicist, astronomer, materials scientist or engineer working on an observation, a simulation, a quantum circuit, a battery experiment, a fluid or particle measurement, or a piece of hardware to build. The field layer spans several subfields rather than one, so the first job is picking the four or five skills the project actually uses.

The twenty-five field skills are vendored from public repositories, unchanged, with their upstream commits in `CREDITS.md`. The 128 lifecycle skills are the shared pipeline at core commit `5d2103f` (5d2103f352596a5cafe91886802c20c6b7b75a2b).

## Start

```bash
git clone https://github.com/LORDOOLAA/lord-research-physics
cd lord-research-physics
python3 skills/capability-profile/scripts/profile.py --init        # writes capabilities.yaml
python3 skills/capability-profile/scripts/profile.py --interview   # the entry interview, eleven questions
python3 skills/capability-profile/scripts/profile.py --check       # blocks on anything unanswered
python3 skills/capability-profile/scripts/profile.py --route       # which journey, and how deep the study can go
```

Then follow the route it prints. If you already have a research question, ideation is skipped and you start at the prior-art check; if you only have an area, ideation runs first. The weeks to your deadline set the depth tier, and the tier caps how many experiments, baselines and ablations the plan may contain.

## What this area covers

- Astronomy: `astropy` for FITS, coordinates, units and time systems.
- Quantum: `qiskit`, `cirq`, `pennylane`, `qutip`.
- Materials and thermodynamics: `pymatgen`, `pycalphad`, `cantera`.
- Simulation: `fluidsim`, `simpy`, `matlab`, `sympy`, `pybamm`, `openpiv`.
- Earth and space data: `geopandas`, `geomaster`, `marine-carbonate-chemistry`.
- Hardware: `lab-hardware-cad` for parametric parts, `fictiv` for quotes and ordering.
- Measurement and compute: `uncertainty-and-units`, `get-available-resources`, `optimize-for-gpu`, `modal`, `datalad` for data provenance, `omero-integration` for microscopy.

## Field skills in this repository (25)

| Skill | What it does |
|---|---|
| `astropy` | Core Python library for astronomy and astrophysics workflows that need Astropy APIs, including units/quantities, coordinates, FITS I/O, tables, time systems, WCS, and cosmology. |
| `cantera` | Runs Cantera homogeneous chemical reactors and evaluates ignition delay with mechanism provenance, conservation checks, and numerical refinement. |
| `cirq` | Google quantum computing framework. Use when targeting Google Quantum AI hardware, designing noise-aware circuits, or running quantum characterization experiments. |
| `datalad` | Retrieves, versions, and publishes scientific datasets with DataLad and git-annex, and captures computational provenance with datalad run, rerun, and containers-run. |
| `fictiv` | Operates Fictiv (app.fictiv.com), the on-demand manufacturing platform, end to end in the user's browser. |
| `fluidsim` | Plans, configures, inspects, restarts, and analyzes bounded FluidSim computational-fluid-dynamics simulations with explicit numerical-validity and HPC safety checks. |
| `geomaster` | Supports geospatial research workflows for remote sensing, vector and raster GIS, spatial statistics, terrain and network analysis, and machine learning for Earth observation. |
| `geopandas` | Guidance and local audit tools for Python workflows that directly use GeoPandas GeoSeries, GeoDataFrame, spatial operations, or vector-data I/O. |
| `get-available-resources` | Detects host inventory and effective CPU, memory, disk, scheduler, container, and accelerator limits when a user asks for resource-aware planning or before a clearly resource-sensitive local workload. |
| `lab-hardware-cad` | Designs laboratory hardware as parametric build123d models and exports STEP, STL and DXF files ready to fabricate. |
| `marine-carbonate-chemistry` | Solves seawater carbonate chemistry with PyCO2SYS for chemical oceanography, ocean acidification, and marine carbon-cycle research. |
| `matlab` | Builds, reviews, migrates, and plans MATLAB or GNU Octave numerical workflows. |
| `modal` | Modal is a serverless cloud platform for running Python on demand, including on-demand GPUs. |
| `omero-integration` | Inspects and automates microscopy data workflows against OMERO.server with omero-py, BlitzGateway, OMERO CLI, tables, annotations, ROIs, rendering, and documented OMERO.web APIs. |
| `openpiv` | Performs Particle Image Velocimetry (PIV) analysis with OpenPIV. |
| `optimize-for-gpu` | GPU-accelerates scientific Python on NVIDIA hardware and verifies that the result is correct and faster. |
| `pennylane` | Builds and differentiates PennyLane quantum circuits, hybrid PyTorch or JAX models, molecular VQE and QAOA workflows. |
| `pybamm` | Simulates lithium-ion battery charge, discharge and rest experiments with PyBaMM, records parameter-set provenance, checks mesh and solver sensitivity, and compares predicted voltage curves with measured cycling data. |
| `pycalphad` | Computes finite-temperature CALPHAD equilibria, phase fractions, and phase compositions from thermodynamic TDB databases using pycalphad. |
| `pymatgen` | Analyzes, validates, converts, and transforms materials structures and computed materials data with pymatgen. |
| `qiskit` | Builds, simulates, transpiles, and executes quantum circuits with Qiskit and IBM Quantum Runtime. |
| `qutip` | Simulate and audit closed and open quantum-system models with QuTiP 5, including deterministic, trajectory, steady-state, spectral, and phase-space workflows. |
| `simpy` | Builds, inspects, tests, and analyzes bounded process-based discrete-event simulations with SimPy. |
| `sympy` | Performs exact symbolic mathematics with SymPy for algebra, calculus, equation solving, symbolic linear algebra, physics, and lambdify or LaTeX code generation. |
| `uncertainty-and-units` | Tracks physical units and propagates measurement uncertainty in scientific calculations using pint and uncertainties. |

## What this repository does not cover

- No electronic-structure theory package (DFT, GW, quantum chemistry) and no lattice-model code. `pymatgen` reads and analyses structures; it does not solve them.
- No telescope or instrument control, no observing-run scheduling, no detector pipelines.
- No finite-element structural or electromagnetic solver. `fluidsim` is bounded CFD, `simpy` is discrete-event.
- No chemistry bench work: synthesis, NMR and mass spec are in the chemistry repo.
- `fictiv` places real orders and spends real money; it stops for approval before any order, quote request or share.

It also does not carry the upstream catalogue's cross-field extras: paper-search APIs, poster and slide templates, image generation, market research. The shared pipeline already does those jobs (`literature-research`, `paper-reader`, `latex-posters`, `scientific-slides`, `scientific-visualization`), so they are not duplicated here. The full list of what was left out and why is in `CREDITS.md`.

## Licence and credits

MIT for the 21 skills written for the pipeline and for everything written for this repository (`LICENSE`, Copyright 2026 Adel Abbas). The vendored skills keep their own licences, MIT for all 25 field skills here and MIT or Apache-2.0 across the lifecycle layer; each one is recorded with its upstream commit in `CREDITS.md` and `upstream.lock`, and every vendored folder carries `ORIGIN.md` and `LICENSE-UPSTREAM`. Nothing vendored has been modified.

Changes to this repository are listed in `CHANGELOG.md`.
