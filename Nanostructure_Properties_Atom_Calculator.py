#!/usr/bin/env python3
"""
Nanostructure Properties & Atom Calculator   (version 1.1, nanoHUB edition)

Copyright (C) 2026 Md. Shabbir Rahman Siam, Al Jubaer

This program is free software: you can redistribute it and/or modify it under the terms of the GNU General
Public License as published by the Free Software Foundation, either version 3 of the License, or (at your
option) any later version. It is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY;
without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU General
Public License for more details. The full license text is in the file LICENSE, which must stay next to this file
(it is also shown in Help > License). If you share this program, share this readable file with LICENSE.

Type 1-3 lattice constants (they are averaged), pick FCC / BCC / HCP and a shape
(Cylinder, Sphere, Rectangle).

  Mode 1  Dimensions -> atoms : give whole-number unit cells (and, if you like, a target area
                                or a target number of atoms),
                                get nm sizes, area and number of atoms.
  Mode 2  Area -> sizes       : give a cross-section area, get several width / length options.

Run:        py Nanostructure_Properties_Atom_Calculator.py
Manual:     Help > Manual (or key F1) inside the program
Self-test:  py Nanostructure_Properties_Atom_Calculator.py selftest
Needs only Python 3 with Tkinter (included in the python.org installer). No other packages.

On nanoHUB: started by middleware/invoke (bin/startsizecalc). 'Save as TXT' then writes the file into the
session's results folder and the file-transfer window (bin/startfilexfer) downloads it to your computer.
"""
import math
import os
import sys
import time

try:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
except ImportError:                       # the calculations still work without a window
    tk = ttk = messagebox = filedialog = None

TITLE = "Nanostructure Properties & Atom Calculator"
VERSION = "v1.1"
AUTHOR = "Md. Shabbir Rahman Siam, Al Jubaer"        # <- change here if you want another name
YEAR = "2026"
UI_FONT = "Segoe UI" if sys.platform.startswith("win") else "Helvetica"   # Linux (nanoHUB) has no Segoe UI
SQRT3 = math.sqrt(3.0)
EPS = 1e-9

# Atom positions inside one cell, as fractions of the cell lengths.
#   FCC 4 atoms (cube a),  BCC 2 atoms (cube a),
#   HCP 4 atoms in the orthohexagonal cell  a x a*sqrt(3) x c  (same density as the 2-atom hexagonal cell)
BASIS = {
    "FCC": [(0, 0, 0), (.5, .5, 0), (.5, 0, .5), (0, .5, .5)],
    "BCC": [(0, 0, 0), (.5, .5, .5)],
    "HCP": [(0, 0, 0), (.5, .5, 0), (.5, 1 / 6, .5), (0, 2 / 3, .5)],
}

# one example with 2 alloying elements, one with 3 (typical bulk lattice constants in nm)
EXAMPLES = {
    "2 alloys: Cu-Ni (FCC)": dict(
        lattice="FCC", names=["Cu", "Ni", ""], a=["0.3615", "0.3524", ""], c=["", "", ""],
        shape="Rectangle", mode="Dimensions -> atoms", x="10", y="10", z="100", d="", area_opt=""),
    "3 alloys: Cu-Ni-Co (FCC)": dict(
        lattice="FCC", names=["Cu", "Ni", "Co"], a=["0.3615", "0.3524", "0.3544"], c=["", "", ""],
        shape="Cylinder", mode="Dimensions -> atoms", x="", y="", z="160", d="", area_opt="25"),
}

LICENSE_NOTICE = """Nanostructure Properties & Atom Calculator
Copyright (C) %s %s

This program is free software: you can redistribute it and/or modify it under the terms of the GNU General
Public License as published by the Free Software Foundation, either version 3 of the License, or (at your
option) any later version.

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the
implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU General Public License
for more details.

You should have received a copy of the GNU General Public License along with this program (file LICENSE).
If not, see <https://www.gnu.org/licenses/>.
""" % (YEAR, AUTHOR)


def read_license_file():
    """The full GNU GPL text from LICENSE (or LICENSE.txt) next to the program (or inside a bundled .exe); None if not found."""
    here = os.path.dirname(os.path.abspath(__file__))
    for base in (getattr(sys, "_MEIPASS", None), here):
        if base:
            try:
                for name in ("LICENSE.txt", "LICENSE"):
                    path = os.path.join(base, name)
                    if os.path.isfile(path):
                        with open(path, encoding="utf-8") as f:
                            return f.read()
            except OSError:
                continue
    return None


# =====================================================================================
# nanoHUB: where to save a file so that the file-transfer (download) window shows it
# =====================================================================================
def on_nanohub():
    """True when the program runs inside a nanoHUB tool session."""
    return bool(os.environ.get("SESSIONDIR"))


def nanohub_results_dir():
    """Returns (folder, is_transfer_folder).
    The file-transfer window started by bin/startfilexfer lists the session's 'results' folder, which is SESSIONDIR
    with 'sessions' replaced by 'results' (the same rule the launcher scripts use). A file saved there can be
    downloaded with the Download button. If that folder is not usable, $HOME is used (not shown by the transfer window).
    The path is never hard-coded: /home itself is not writable on nanoHUB."""
    sd = os.environ.get("SESSIONDIR", "")
    candidates = []
    if sd:
        res = sd.replace("sessions", "results", 1)
        candidates.append((res, res != sd))
    candidates.append((os.environ.get("HOME") or ".", False))
    for folder, transfer in candidates:
        try:
            os.makedirs(folder, exist_ok=True)
            if os.access(folder, os.W_OK):
                return folder, transfer
        except OSError:
            continue
    raise OSError("No writable folder was found (tried the session results folder and HOME).")


ABOUT_TEXT = ("%s  %s\n\nAuthor: %s\nCopyright (C) %s %s\n\nLicense: GNU General Public License, version 3 or later (Help > License).\n\n"
              "Calculates whole-cell sizes and atom numbers of cylinders, spheres and rectangular wires "
              "for FCC, BCC and HCP lattices with averaged lattice constants.\n\nThe manual is in Help > Manual (F1)."
              % (TITLE, VERSION, AUTHOR, YEAR, AUTHOR))

MANUAL_TEXT = r"""# Nanostructure Properties & Atom Calculator - User Manual

Version 1.1, by Md. Shabbir Rahman Siam & Al Jubaer

## 1. What this program does

Before you build a nanowire for a molecular dynamics study you must decide its size. This is not a free choice: a crystal is made of unit cells, so only certain sizes exist, and the number of atoms follows from the size and the lattice. This calculator does that bookkeeping.

You give it the lattice constants of your material(s), the lattice type and a shape. It gives you the real sizes in nm, the cross-section area, the slenderness ratio and the exact number of atoms. It can also work backwards from an area: you type an area and it suggests whole-cell widths and lengths that come close.

It is only a calculator. It does not write structure files and does not run simulations.

## 2. Starting the program

- Install Python 3 from python.org (the standard installer includes Tkinter). No other package is needed.
- Double-click `Nanostructure_Properties_Atom_Calculator.py`, or type `py Nanostructure_Properties_Atom_Calculator.py` in Command Prompt.
- `py Nanostructure_Properties_Atom_Calculator.py selftest` runs the built-in checks without a window. It must end with ALL CHECKS PASSED.

### 2.1 On nanoHUB

On nanoHUB the program opens in the tool window, with a small file-transfer window next to it. 'Save as TXT...' does not open a file dialog there: it saves the file in the results folder of your session, with the date and time in its name, and the status line shows the name. In the file-transfer window select that file and click Download to get it on your own computer. The Copy results button is not shown on nanoHUB, because the clipboard of the remote session is not the clipboard of your computer.

## 3. The window

- Left: the form. Section 1 is the atoms and lattice, section 2 is the shape and size.
- Buttons at the top: Calculate (or press Enter), Copy results (not shown on nanoHUB), Save as TXT... (or press Ctrl+S) and the two example buttons.
- The dividing line between the form and the results can be dragged. The form has scroll bars, so nothing is cut off in a small window.
- Save as TXT: saves exactly what is shown on the right (results, area or atoms check, tables and the lattice) as a text file with the program name, date and copyright line. Press Calculate first; with nothing calculated there is nothing to save. The file opens in Notepad; the tables line up in a fixed-width font such as Consolas. On nanoHUB see section 2.1.
- Right: the results. A wrong input is listed here in red and also shown in a message box.
- Help menu: Manual (F1), License, About.

## 4. Atoms and lattice

### 4.1 Averaging

Choose FCC, BCC or HCP. Type the lattice constant a (nm) of Material 1. If your material is an alloy or a graded wire of 2 or 3 elements, fill Material 2 and Material 3 too. HCP also needs c (nm). The name column is optional and only decorates the result.

A wire is one crystal, so it needs ONE lattice constant. The program uses the simple (arithmetic) mean of the constants you typed. Example: Cu 0.3615 nm and Ni 0.3524 nm give a = 0.35695 nm. The 'mismatch' value in the form is (largest - smallest) / mean. Below about 5 % the averaged lattice is a good compromise; above that each element is noticeably strained and LAMMPS will relax it.

Use the lattice constant that your interatomic potential gives, not a textbook value, otherwise the wire starts out strained.

### 4.2 Atoms per unit cell

```
FCC : cubic cell a x a x a,                4 atoms
BCC : cubic cell a x a x a,                2 atoms
HCP : orthohexagonal cell a x a*sqrt(3) x c, 4 atoms
```

HCP is normally drawn with a 2-atom hexagonal cell. The program uses the rectangular (orthohexagonal) cell with 4 atoms because the wire has to be built from rectangular blocks. Both have the same atom density. The wire axis (length) is along c; W counts cells of a and H counts cells of a*sqrt(3).

## 5. Shapes and why sizes are whole numbers

- Rectangle: width W, height H and length L. A square wire is a rectangle with W = H. In FCC and BCC, W and H are both measured in cells of a. In HCP H is in cells of a*sqrt(3).
- Cylinder: diameter D and length L.
- Sphere: diameter D only.

You type whole numbers of unit cells because a crystal is built from complete cells. A half cell would leave an atomic plane half empty, and with a periodic boundary along the wire a length that is not a whole number of cells would put atoms on top of their own periodic images. The program shows the real size: size in nm = number of cells x cell length.

## 6. Dimensions -> atoms

Choose 'Dimensions -> atoms', type the integers and press Calculate. You get the sizes in nm, the area, the slenderness ratio (length / diameter, or length / the smaller side) and the number of atoms.

### 6.1 How the number of atoms is found

- Rectangle: atoms = W cells x H cells x L cells x atoms per cell. Example FCC 10 x 10 x 100 cells x 4 = 40,000.
- Cylinder: for one cell of length the program counts every lattice atom whose centre is inside the circle of diameter D, then multiplies by the number of cells in L.
- Sphere: every lattice atom whose centre is inside the sphere of diameter D is counted.

The counting is exact, not a volume estimate. A volume estimate (volume x density) is a little off, because atoms at the surface are either in or out. For Cu-Ni with D = 16 cells and L = 100 cells the exact count is 79,700 while the volume estimate gives 80,419.

### 6.2 The optional target area

Often you do not care about the integers; you want a certain cross-section area, for example the same area as a paper. Type it in 'Target area' (nm2). For a sphere this is the area of its great circle.

- Leave the size boxes (W and H, or D) EMPTY: the program chooses the whole-cell size whose area is closest to your target. You still type the length L.
- Type only W: the program chooses the best H. Type only H: it chooses the best W.
- Type all sizes: your numbers are used, and the program tells you how close their area is to the target.

Below the normal result you get an 'Area check':

- the target area, the area you really got and the difference in percent,
- the next smaller and the next larger area that whole cells can give,
- how much the area changes when one cell is added to the width (the area steps),
- a table of the closest whole-cell sizes with their areas, differences and atom numbers (for the length L you typed).

Why an exact area is usually impossible: with whole cells the area can only take certain values (for a rectangle (W x a) x (H x a) for integer W and H). A target such as 20.00 nm2 is only reached if one of these values happens to equal it. The program therefore shows the neighbouring achievable areas, so you can accept one of them or change the target.

### 6.3 The optional target number of atoms

Sometimes the number of atoms is what limits you (computer time), so you want a wire with about N atoms. Type it in 'Target number of atoms'. It works like the target area; use EITHER the area OR the number of atoms, not both.

- Leave the size boxes (W and H, or D) EMPTY: the program chooses the whole-cell size whose atom number is closest to your target.
- Type L: every option has that length. Leave L EMPTY as well: the lengths come from the 'Length / width ratios' box (default 5, 10, 15), so the options show different widths AND lengths.
- Type some of the sizes: the others are chosen around them.

You get an 'Atoms check' under the result:

- the target, the atoms you really got and the difference,
- the next smaller and the next larger atom number that whole cells can give,
- why the number moves in steps (for a rectangle with a fixed L the atom number is W x H x L x atoms per cell, so only multiples of L x atoms per cell are possible; for a cylinder or sphere the steps are shown),
- a table of the closest options with sizes in cells and nm, area, slenderness and atoms.

An exact atom number is only possible if it happens to be one of these values. Example: FCC (4 atoms per cell), Cu-Ni, L = 100 cells and a target of 50,001 atoms. Every rectangle then has a multiple of 400 atoms, so the program offers 48,400 atoms (W = 11, H = 11) and 50,400 atoms (W = 14, H = 9). Even 50,000 is not offered, because it needs a 5 x 25 cross-section, and rectangle options are limited to sides within a factor of 2 of each other. If you leave L empty as well, the program can also change the length and finds many more possibilities (for example exactly 40,000 atoms as 10 x 10 x 100 cells or as 20 x 10 x 50 cells).

## 7. Area -> sizes

Choose 'Area -> sizes', type the area and press Calculate. You get the 5 whole-cell cross-sections closest to that area (option 1 is the closest). For a cylinder and a rectangle each option is listed with several lengths. You decide the lengths by typing length / width ratios, default 5, 10, 15. Length = ratio x diameter (or smaller side), rounded to whole cells. The 'Diff %' column tells how far the area is from your target.

Rectangular options are limited to cross-sections with sides within a factor of 2 of each other. In FCC and BCC, W x H and H x W are the same wire, so only one is shown. In HCP they are different and both can appear.

## 8. Reading the results

- Cells and nm: every size is shown both as a whole number of cells and in nm.
- Area: rectangle W x H; cylinder pi D^2 / 4; sphere pi D^2 / 4 (great circle). These use the distance between atom centres, which is the usual convention in papers.
- Slenderness: length / diameter, or length / the smaller side. Common advice: at least 5 for tension tests and at least 10 for vibration (beam) studies.
- Number of atoms: see 6.1. The text under it shows how it was obtained.

## 9. Error messages

Every message names the input and gives the reason. All problems are shown together.

| Message                                          | Meaning                                                         |
|--------------------------------------------------|-----------------------------------------------------------------|
| lattice constant a must be a positive number     | the a field is empty, has text, or is 0 or negative             |
| lattice constant c must be ... for HCP           | HCP needs c for every material you filled in                    |
| must be a whole number of unit cells             | a size has a decimal part; the nearest whole numbers are given  |
| must be 1 or more                                | a size of 0 or less                                             |
| Cross-section area must be a positive number     | the area field is empty, has text, or is 0 or negative          |
| Target area ... must be a positive number        | the optional target area was typed wrongly                      |
| Target number of atoms must be a whole number    | the optional atom target must be a whole number, 1 or more      |
| Type either a target area or a target number ... | both optional targets were filled; they ask for different sizes |
| Length / width ratios must be ...                | type 1 to 6 positive numbers separated by commas                |

## 10. Worked examples

### 10.1 Cu-Ni rectangle (example button 1)

Cu 0.3615 nm and Ni 0.3524 nm, FCC: a = 0.35695 nm. Rectangle W = 10, H = 10, L = 100 cells gives 3.5695 x 3.5695 x 35.695 nm, area 12.74 nm2, L/W = 10 and 40,000 atoms.

### 10.2 Cu-Ni-Co cylinder with a target area (example button 2)

Cu 0.3615, Ni 0.3524, Co 0.3544 nm: a = 0.35610 nm. Cylinder, D left empty, L = 160 cells, target area 25 nm2. The program chooses D = 16 cells (area 25.50 nm2, +2 %), L = 160 cells = 56.98 nm and 127,520 atoms. The Area check shows the next smaller and next larger achievable areas and the other close diameters.

### 10.3 Finding sizes for an area

Mode 'Area -> sizes', FCC, rectangle, area 20 nm2, ratios 5, 10, 15: you get several (W, H) pairs with an area near 20 nm2, each with three lengths and the atom number.

## 11. Limits

- One lattice for the whole structure, with averaged constants. No core-shell, graded or multilayer structures.
- Perfect crystal: no vacancies, dislocations or grain boundaries.
- FCC and BCC axes are [100]; the HCP wire axis is c.
- Cylinders and spheres are cut from the lattice; the surface is stepped, as in real atomistic models.
- The rectangle atom count assumes a periodic block of whole cells (cells x atoms per cell). A model that also keeps the outermost plane on the far side has a few more atoms.
- The program checks the geometry, not the physics; it does not know whether your potential describes the structure.

## 12. License

Copyright (C) 2026 Md. Shabbir Rahman Siam & Al Jubaer. This program is free software, released under the GNU General Public License, version 3 or later, WITHOUT ANY WARRANTY. You may use, copy, change and share it. When you share it, changed or not, you must share it under the same license, together with the readable source code and the file LICENSE. Help > License shows the notice and, when the file LICENSE is next to the program, the full license text.

Suggested citation: Md. Shabbir Rahman Siam, Al Jubaer , Nanostructure Properties & Atom Calculator, version 1.1, 2026.
"""


# =====================================================================================
# calculations (no window needed)
# =====================================================================================
def round_half_up(v):
    return int(math.floor(v + 0.5))


def make_lattice(kind, a_list, c_list=None):
    """Average the entered lattice constants and give the cell lengths."""
    a = sum(a_list) / len(a_list)
    if kind == "HCP":
        c = sum(c_list) / len(c_list)
        lx, ly, lz = a, a * SQRT3, c
    else:
        c = a
        lx = ly = lz = a
    spread = (max(a_list) - min(a_list)) / a * 100.0 if len(a_list) > 1 else 0.0
    return dict(kind=kind, a=a, c=c, lx=lx, ly=ly, lz=lz, basis=BASIS[kind], atoms=len(BASIS[kind]),
                spread=spread, n_mat=len(a_list))


def _span(n, L, f, lo, hi):
    """How many positions (k+f)*L, k = 0..n, lie in [lo, hi] and inside the block [0, n*L]."""
    lo, hi = max(lo, 0.0), min(hi, n * L)
    if hi < lo - EPS:
        return 0
    kmin = max(int(math.ceil((lo - EPS) / L - f)), 0)
    kmax = min(int(math.floor((hi + EPS) / L - f)), n)
    return max(0, kmax - kmin + 1)


def _frame(lat, D):
    """A block of cells that surely holds a circle/sphere of diameter D, and its symmetric centre."""
    nx = int(math.ceil(D / lat["lx"] - 1e-9)) + 1
    ny = int(math.ceil(D / lat["ly"] - 1e-9)) + 1
    nz = int(math.ceil(D / lat["lz"] - 1e-9)) + 1
    cx = nx * lat["lx"] / 2.0
    # HCP rows in y are symmetric about Ly*(1/3 + m/2); cubic rows about any multiple of Ly/4
    cy = lat["ly"] * (1 / 3 + round_half_up(ny - 2 / 3) / 2.0) if lat["kind"] == "HCP" else ny * lat["ly"] / 2.0
    cz = nz * lat["lz"] / 2.0
    return nx, ny, nz, cx, cy, cz


def cylinder_atoms_per_cell_layer(lat, D):
    """Atoms of the cross-section for ONE unit cell of length: multiply by the number of cells in z."""
    nx, ny, nz, cx, cy, cz = _frame(lat, D)
    R2 = (D / 2.0) ** 2 + EPS
    total = 0
    for fx, fy, fz in lat["basis"]:
        for kx in range(nx + 1):
            x = (kx + fx) * lat["lx"]
            if x > nx * lat["lx"] + EPS:
                break
            r2 = R2 - (x - cx) ** 2
            if r2 >= 0:
                h = math.sqrt(r2)
                total += _span(ny, lat["ly"], fy, cy - h, cy + h)
    return total


def sphere_atoms(lat, D):
    nx, ny, nz, cx, cy, cz = _frame(lat, D)
    R2 = (D / 2.0) ** 2 + EPS
    total = 0
    for fx, fy, fz in lat["basis"]:
        for kx in range(nx + 1):
            x = (kx + fx) * lat["lx"]
            if x > nx * lat["lx"] + EPS:
                break
            rx = R2 - (x - cx) ** 2
            if rx < 0:
                continue
            for ky in range(ny + 1):
                y = (ky + fy) * lat["ly"]
                if y > ny * lat["ly"] + EPS:
                    break
                r2 = rx - (y - cy) ** 2
                if r2 >= 0:
                    h = math.sqrt(r2)
                    total += _span(nz, lat["lz"], fz, cz - h, cz + h)
    return total


def calc_dimensions(lat, shape, n):
    """Whole-cell sizes -> nm sizes, area and number of atoms.  n = dict of integers (x, y, z, d)."""
    lx, ly, lz = lat["lx"], lat["ly"], lat["lz"]
    if shape == "Rectangle":
        w, h, L = n["x"] * lx, n["y"] * ly, n["z"] * lz
        return dict(shape=shape, w=w, h=h, L=L, area=w * h, slender=L / min(w, h),
                    atoms=n["x"] * n["y"] * n["z"] * lat["atoms"],
                    how="%d x %d x %d cells x %d atoms per cell" % (n["x"], n["y"], n["z"], lat["atoms"]))
    D = n["d"] * lx
    if shape == "Cylinder":
        per = cylinder_atoms_per_cell_layer(lat, D)
        return dict(shape=shape, D=D, L=n["z"] * lz, area=math.pi * D * D / 4.0, slender=n["z"] * lz / D,
                    atoms=per * n["z"], how="%d atoms in the circle per cell of length x %d cells" % (per, n["z"]))
    return dict(shape=shape, D=D, area=math.pi * D * D / 4.0, vol=math.pi * D ** 3 / 6.0,
                atoms=sphere_atoms(lat, D), how="atoms counted one by one inside the sphere")


def _rect_candidates(lat, area, max_aspect=2.0):
    """All (|area difference|, nx, ny) with a reasonably proportioned cross-section, nearest first."""
    lx, ly = lat["lx"], lat["ly"]
    nmax = int(math.sqrt(max_aspect * area) / min(lx, ly)) + 3
    cand = []
    for nx in range(1, nmax + 1):
        for ny in range(1, nmax + 1):
            if lat["kind"] != "HCP" and ny > nx:       # in a cube, W x H and H x W are the same wire
                continue
            w, h = nx * lx, ny * ly
            if max(w, h) / min(w, h) > max_aspect:
                continue
            cand.append((abs(w * h - area), nx, ny))
    cand.sort()
    return cand


def area_options(lat, shape, area, ratios, count=5, fixed_z=None):
    """Whole-cell sizes whose cross-section area is closest to 'area'.
    Lengths come from the length/width ratios, or are all 'fixed_z' cells when that is given."""
    lx, ly, lz = lat["lx"], lat["ly"], lat["lz"]
    rows = []
    if shape in ("Cylinder", "Sphere"):
        c0 = max(1, round_half_up(math.sqrt(4 * area / math.pi) / lx))
        ds = sorted(range(max(1, c0 - 4), c0 + 5), key=lambda d: abs(math.pi * (d * lx) ** 2 / 4 - area))[:count]
        for d in ds:
            D = d * lx
            A = math.pi * D * D / 4.0
            diff = (A / area - 1) * 100
            if shape == "Sphere":
                rows.append(dict(d=d, D=D, area=A, diff=diff, atoms=sphere_atoms(lat, D)))
                continue
            per = cylinder_atoms_per_cell_layer(lat, D)
            nzs = [fixed_z] if fixed_z else [max(1, round_half_up(r * D / lz)) for r in ratios]
            for nz in nzs:
                rows.append(dict(d=d, D=D, z=nz, L=nz * lz, area=A, diff=diff, ratio=nz * lz / D, atoms=per * nz))
        return rows
    for _, nx, ny in _rect_candidates(lat, area)[:count]:
        w, h = nx * lx, ny * ly
        nzs = [fixed_z] if fixed_z else [max(1, round_half_up(r * min(w, h) / lz)) for r in ratios]
        for nz in nzs:
            rows.append(dict(x=nx, y=ny, z=nz, w=w, h=h, L=nz * lz, area=w * h, diff=(w * h / area - 1) * 100,
                             ratio=nz * lz / min(w, h), atoms=nx * ny * nz * lat["atoms"]))
    return rows


def area_neighbours(lat, shape, area):
    """The achievable areas just below and just above the target: (text, area) or None for each."""
    lx, ly = lat["lx"], lat["ly"]
    items = []
    if shape in ("Cylinder", "Sphere"):
        c0 = max(1, round_half_up(math.sqrt(4 * area / math.pi) / lx))
        for d in range(max(1, c0 - 6), c0 + 7):
            items.append((math.pi * (d * lx) ** 2 / 4.0, "D = %d cells" % d))
    else:
        for _, nx, ny in _rect_candidates(lat, area):
            items.append((nx * lx * ny * ly, "W = %d, H = %d cells" % (nx, ny)))
    below = max((i for i in items if i[0] <= area + 1e-12), key=lambda i: i[0], default=None)
    above = min((i for i in items if i[0] >= area - 1e-12), key=lambda i: i[0], default=None)
    return below, above


def choose_from_area(lat, shape, area, n):
    """Fill the sizes that were left empty with the whole-cell sizes closest to the target area."""
    lx, ly = lat["lx"], lat["ly"]
    notes = []
    if shape in ("Cylinder", "Sphere"):
        if n.get("d") is None:
            n["d"] = area_options(lat, shape, area, [], 1, fixed_z=n.get("z") or 1)[0]["d"]
            notes.append("Diameter chosen from the target area: D = %d cells." % n["d"])
        return notes
    if n["x"] is None and n["y"] is None:
        r = area_options(lat, shape, area, [], 1, fixed_z=n.get("z") or 1)[0]
        n["x"], n["y"] = r["x"], r["y"]
        notes.append("Width and height chosen from the target area: W = %d, H = %d cells." % (n["x"], n["y"]))
    elif n["y"] is None:
        h = area / (n["x"] * lx) / ly
        n["y"] = min((max(1, int(math.floor(h))), max(1, int(math.floor(h)) + 1)),
                     key=lambda k: abs(n["x"] * lx * k * ly - area))
        notes.append("Height chosen from the target area: H = %d cells." % n["y"])
    elif n["x"] is None:
        w = area / (n["y"] * ly) / lx
        n["x"] = min((max(1, int(math.floor(w))), max(1, int(math.floor(w)) + 1)),
                     key=lambda k: abs(k * lx * n["y"] * ly - area))
        notes.append("Width chosen from the target area: W = %d cells." % n["x"])
    return notes


def choose_length(lat, shape, n, ratios):
    """If L was left empty, take it from the length/width ratio closest to 10."""
    notes = []
    if shape != "Sphere" and n.get("z") is None:
        rho = min(ratios, key=lambda r: abs(r - 10.0)) if ratios else 10.0
        ref = n["d"] * lat["lx"] if shape == "Cylinder" else min(n["x"] * lat["lx"], n["y"] * lat["ly"])
        n["z"] = max(1, round_half_up(rho * ref / lat["lz"]))
        notes.append("Length chosen from the ratio L / width = %g: L = %d cells." % (rho, n["z"]))
    return notes


def atoms_candidates(lat, shape, target, ratios, fixed_z=None, fix=None):
    """Whole-cell sizes and their exact atom numbers, sorted by closeness to the target number of atoms.
    fixed_z : length in cells that every option must have (None: lengths come from the ratios)
    fix     : sizes the user already typed, for example {'x': 12}"""
    fix = fix or {}
    lx, ly, lz, cell = lat["lx"], lat["ly"], lat["lz"], lat["atoms"]
    limit = target * 2.5 + 100
    rows = []

    def nz_list(ref):
        if fixed_z:
            return [fixed_z]
        return sorted({max(1, round_half_up(r * ref / lz)) for r in ratios}) or [max(1, round_half_up(10.0 * ref / lz))]

    if shape == "Sphere":
        for d in ([fix["d"]] if "d" in fix else range(1, 600)):
            D = d * lx
            a = sphere_atoms(lat, D)
            rows.append(dict(d=d, D=D, area=math.pi * D * D / 4.0, atoms=a, aspect=1.0, ratio=10.0))
            if "d" not in fix and a > limit and d > 3:
                break
    elif shape == "Cylinder":
        for d in ([fix["d"]] if "d" in fix else range(1, 600)):
            D = d * lx
            per = cylinder_atoms_per_cell_layer(lat, D)
            amin = None
            for nz in nz_list(D):
                a = per * nz
                amin = a if amin is None else min(amin, a)
                rows.append(dict(d=d, D=D, z=nz, L=nz * lz, area=math.pi * D * D / 4.0, ratio=nz * lz / D, atoms=a, aspect=1.0))
            if "d" not in fix and amin > limit and d > 3:
                break
    else:
        max_aspect = 3.0 if fix else 2.0
        for nx in ([fix["x"]] if "x" in fix else range(1, 600)):
            w = nx * lx
            if "y" in fix:
                ys = [fix["y"]]
            else:
                ys = range(max(1, int(math.ceil(w / max_aspect / ly - 1e-9))), int(math.floor(w * max_aspect / ly + 1e-9)) + 1)
            amin = None
            for ny in ys:
                h = ny * ly
                if max(w, h) / min(w, h) > max_aspect + 1e-9:
                    continue
                if lat["kind"] != "HCP" and not fix and ny > nx:     # in a cube W x H and H x W are the same wire
                    continue
                for nz in nz_list(min(w, h)):
                    a = nx * ny * nz * cell
                    amin = a if amin is None else min(amin, a)
                    rows.append(dict(x=nx, y=ny, z=nz, w=w, h=h, L=nz * lz, area=w * h, ratio=nz * lz / min(w, h),
                                     atoms=a, aspect=max(w, h) / min(w, h)))
            if "x" not in fix and amin is not None and amin > limit and nx > 3:
                break
    for r in rows:
        r["adiff"] = (r["atoms"] / float(target) - 1.0) * 100.0
    rows.sort(key=lambda r: (abs(r["atoms"] - target), r["aspect"], abs(r["ratio"] - 10.0)))
    return rows


def atoms_neighbours(rows, target):
    """The achievable atom numbers just below and just above the target (rows, or None)."""
    below = max((r for r in rows if r["atoms"] < target), key=lambda r: r["atoms"], default=None)
    above = min((r for r in rows if r["atoms"] > target), key=lambda r: r["atoms"], default=None)
    return below, above


def desc_row(shape, r):
    if shape == "Rectangle":
        return "W = %d, H = %d, L = %d cells" % (r["x"], r["y"], r["z"])
    if shape == "Cylinder":
        return "D = %d, L = %d cells" % (r["d"], r["z"])
    return "D = %d cells" % r["d"]


def fill_sizes(lat, shape, n, area_t, atoms_t, ratios):
    """Fill every size left empty from the target (area or number of atoms). Returns (notes, length_was_chosen)."""
    z_auto = shape != "Sphere" and n.get("z") is None
    if atoms_t is not None:
        fix = {k: n[k] for k in ("x", "y", "d") if n.get(k) is not None}
        best = atoms_candidates(lat, shape, atoms_t, ratios, n.get("z"), fix)[0]
        filled = [k for k in ("x", "y", "d", "z") if n.get(k) is None and k in best]
        for k in filled:
            n[k] = best[k]
        notes = ["Sizes chosen from the target number of atoms: %s." % desc_row(shape, best)] if filled else []
        return notes, z_auto
    notes = choose_from_area(lat, shape, area_t, n)
    notes += choose_length(lat, shape, n, ratios)
    return notes, z_auto


def table_lines(shape, rows, key="diff", per_row=False):
    """Aligned text table of options. key = which difference to show (area 'diff' or atoms 'adiff').
    Rows with the same size share an option number unless per_row is True."""
    if shape == "Sphere":
        hdr = "%-7s %-9s %-10s %-12s %-9s %12s" % ("Option", "D cells", "D (nm)", "Area (nm\u00b2)", "Diff %", "Atoms")
        return hdr, ["%-7d %-9d %-10.4f %-12.4f %-+9.2f %12s" % (i + 1, r["d"], r["D"], r["area"], r[key], fmt(r["atoms"]))
                     for i, r in enumerate(rows)]
    out, opt, last = [], 0, None
    if shape == "Cylinder":
        hdr = "%-7s %-8s %-9s %-10s %-10s %-11s %-8s %-7s %12s" % (
            "Option", "D cells", "L cells", "D (nm)", "L (nm)", "Area (nm\u00b2)", "Diff %", "L/D", "Atoms")
        for r in rows:
            if per_row or r["d"] != last:
                opt, last = opt + 1, r["d"]
            out.append("%-7d %-8d %-9d %-10.4f %-10.3f %-11.4f %-+8.2f %-7.2f %12s" % (
                opt, r["d"], r["z"], r["D"], r["L"], r["area"], r[key], r["ratio"], fmt(r["atoms"])))
        return hdr, out
    hdr = "%-7s %-8s %-8s %-9s %-9s %-9s %-10s %-11s %-8s %-7s %12s" % (
        "Option", "W cells", "H cells", "L cells", "W (nm)", "H (nm)", "L (nm)", "Area (nm\u00b2)", "Diff %", "L/W", "Atoms")
    for r in rows:
        if per_row or (r["x"], r["y"]) != last:
            opt, last = opt + 1, (r["x"], r["y"])
        out.append("%-7d %-8d %-8d %-9d %-9.4f %-9.4f %-10.3f %-11.4f %-+8.2f %-7.2f %12s" % (
            opt, r["x"], r["y"], r["z"], r["w"], r["h"], r["L"], r["area"], r[key], r["ratio"], fmt(r["atoms"])))
    return hdr, out


def read_count(text, label, errors):
    try:
        v = float(text.strip().replace(",", "."))
        if not math.isfinite(v) or v < 1 or abs(v - round(v)) > 1e-9:
            raise ValueError
        return int(round(v))
    except ValueError:
        errors.append("%s must be a whole number of atoms, 1 or more (you typed '%s')." % (label, text.strip()))
        return None


def read_ratios(text, errors):
    try:
        r = [float(t) for t in text.replace(";", ",").replace(" ", ",").split(",") if t]
        if not r or any(x <= 0 or not math.isfinite(x) for x in r) or len(r) > 6:
            raise ValueError
        return r
    except ValueError:
        errors.append("Length / width ratios must be 1 to 6 positive numbers separated by commas, for example 5, 10, 15.")
        return []


# =====================================================================================
# reading the form (every wrong input is reported with its name and the reason)
# =====================================================================================
def read_lattice(kind, names, a_txt, c_txt):
    errors, a_list, c_list, used = [], [], [], []
    for i in range(3):
        a_s, c_s = a_txt[i].strip(), c_txt[i].strip()
        if not a_s and not (kind == "HCP" and c_s):
            continue
        label = "Material %d" % (i + 1)
        ok = True
        try:
            a = float(a_s.replace(",", "."))
            if not (a > 0 and math.isfinite(a)):
                raise ValueError
        except ValueError:
            errors.append("%s lattice constant a must be a positive number in nm (you typed '%s')." % (label, a_s))
            ok = False
        c = None
        if kind == "HCP":
            try:
                c = float(c_s.replace(",", "."))
                if not (c > 0 and math.isfinite(c)):
                    raise ValueError
            except ValueError:
                errors.append("%s lattice constant c must be a positive number in nm for HCP (you typed '%s')." % (label, c_s))
                ok = False
        if ok:
            a_list.append(a)
            c_list.append(c)
            used.append(names[i].strip() or "Material %d" % (i + 1))
    if not a_list and not errors:
        errors.append("Enter the lattice constant a of at least Material 1.")
    return a_list, c_list, used, errors


def read_int(text, label, errors):
    s = text.strip()
    try:
        v = float(s.replace(",", "."))
    except ValueError:
        errors.append("%s must be a whole number of unit cells (you typed '%s')." % (label, s))
        return None
    if not math.isfinite(v) or v < 1:
        errors.append("%s must be 1 or more (you typed %s)." % (label, s))
        return None
    if abs(v - round(v)) > 1e-9:
        errors.append("%s must be a whole number of unit cells (you typed %s). Nearest whole numbers: %d or %d."
                      % (label, s, math.floor(v), math.ceil(v)))
        return None
    return int(round(v))


def read_area(text, label, errors):
    try:
        v = float(text.strip().replace(",", "."))
        if not (v > 0 and math.isfinite(v)):
            raise ValueError
        return v
    except ValueError:
        errors.append("%s must be a positive number in nm\u00b2 (you typed '%s')." % (label, text.strip()))
        return None


def fmt(n):
    return "{:,}".format(int(n))


# =====================================================================================
# the window
# =====================================================================================
class ScrollFrame(ttk.Frame if ttk else object):
    """A frame with vertical and horizontal scroll bars, so a long form is never cut off in a small window."""

    def __init__(self, parent, width=500):
        super().__init__(parent)
        self.canvas = tk.Canvas(self, highlightthickness=0, width=width)
        vsb = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        hsb = ttk.Scrollbar(self, orient="horizontal", command=self.canvas.xview)
        self.inner = ttk.Frame(self.canvas)
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        hsb.pack(side="bottom", fill="x")
        vsb.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        for ev in ("<MouseWheel>", "<Button-4>", "<Button-5>"):       # Windows / macOS, and Linux (nanoHUB)
            self.bind_all(ev, self._wheel, add="+")

    def _wheel(self, e):
        w = self.winfo_containing(e.x_root, e.y_root)
        while w is not None:
            if w is self:
                num = getattr(e, "num", 0)
                if num == 4:
                    step = -1
                elif num == 5:
                    step = 1
                else:
                    step = int(-1 * (e.delta / 120)) or (-1 if e.delta > 0 else 1)
                self.canvas.yview_scroll(step, "units")
                return
            w = w.master


def fit_geometry(win, width, height):
    """'WxH' no larger than the screen (the nanoHUB viewer is smaller than a desktop monitor)."""
    return "%dx%d" % (min(width, win.winfo_screenwidth() - 20), min(height, win.winfo_screenheight() - 70))


class App(tk.Tk if tk else object):
    def __init__(self):
        super().__init__()
        self.title("%s %s" % (TITLE, VERSION))
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        w, h = min(1180, sw - 20), min(780, sh - 70)                  # fit the screen / the nanoHUB viewer
        self.geometry("%dx%d" % (w, h))
        self.minsize(min(640, w), min(460, h))
        self.left_width = 500 if sw >= 1000 else max(340, int(sw * 0.5))
        self.v = {}
        self.has_result = False
        style = ttk.Style(self)
        if not sys.platform.startswith("win"):
            try:
                style.theme_use("clam")                                   # looks cleaner than the old default on Linux
            except Exception:
                pass
        style.configure(".", font=(UI_FONT, 10))
        style.configure("TButton", padding=(10, 5))
        style.configure("Go.TButton", font=(UI_FONT, 10, "bold"), padding=(18, 7))
        menubar = tk.Menu(self)
        helpmenu = tk.Menu(menubar, tearoff=0)
        helpmenu.add_command(label="Manual", command=self.on_manual, accelerator="F1")
        helpmenu.add_command(label="License", command=self.on_license)
        helpmenu.add_command(label="About", command=self.on_about)
        menubar.add_cascade(label="Help", menu=helpmenu)
        self.config(menu=menubar)
        self.bind("<F1>", self.on_manual)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.pane = ttk.PanedWindow(self, orient="horizontal")        # the divider can be dragged
        self.pane.grid(row=0, column=0, columnspan=2, sticky="nsew")
        self._left()
        self._right()
        self.status = tk.StringVar(value="Fill in the form and press Calculate.   (Help > Manual or F1)")
        ttk.Label(self, textvariable=self.status, relief="sunken", anchor="w", padding=(8, 3)).grid(
            row=1, column=0, columnspan=2, sticky="ew")
        self._update()
        self._show_intro()

    def _var(self, key, default=""):
        self.v[key] = tk.StringVar(value=default)
        return self.v[key]

    # ---------------------------------------------------------------- form
    def _left(self):
        self.scroll = ScrollFrame(self.pane, width=self.left_width)
        self.pane.add(self.scroll, weight=0)
        left = ttk.Frame(self.scroll.inner, padding=(12, 8, 6, 8))
        left.pack(fill="both", expand=True)
        ttk.Label(left, text=TITLE, font=(UI_FONT, 17, "bold")).pack(anchor="w", pady=(0, 6))
        ex = ttk.Frame(left)
        ex.pack(fill="x", pady=(0, 8))
        ttk.Label(ex, text="Examples:").pack(side="left", padx=(0, 6))
        for name in EXAMPLES:
            ttk.Button(ex, text=name, command=lambda n=name: self.load_example(n)).pack(side="left", padx=(0, 6))

        bar = ttk.Frame(left)
        bar.pack(fill="x", pady=(0, 8))
        ttk.Button(bar, text="Calculate", style="Go.TButton", command=self.calculate).pack(side="left")
        if not on_nanohub():          # the clipboard of a remote nanoHUB session is not the user's clipboard
            ttk.Button(bar, text="Copy results", command=self.copy).pack(side="left", padx=8)
        ttk.Button(bar, text="Save as TXT...", command=self.save_txt).pack(side="left", padx=(0 if not on_nanohub() else 8, 0))
        self.bind("<Return>", lambda e: self.calculate())
        self.bind("<Control-s>", lambda e: self.save_txt())

        box1 = ttk.LabelFrame(left, text="1. Atoms and lattice", padding=(10, 6))
        box1.pack(fill="x", pady=(0, 8))
        top = ttk.Frame(box1)
        top.pack(fill="x")
        ttk.Label(top, text="Crystal structure").pack(side="left", padx=(0, 8))
        cb = ttk.Combobox(top, textvariable=self._var("lattice", "FCC"), values=list(BASIS), state="readonly", width=8)
        cb.pack(side="left")
        cb.bind("<<ComboboxSelected>>", lambda e: self._update())
        tbl = ttk.Frame(box1)
        tbl.pack(fill="x", pady=(8, 2))
        self.c_entries = []
        for j, h in enumerate(("", "Name (optional)", "a (nm)", "c (nm, HCP only)")):
            ttk.Label(tbl, text=h, font=(UI_FONT, 9, "bold")).grid(row=0, column=j, padx=3, sticky="w")
        for i in range(3):
            ttk.Label(tbl, text="Material %d" % (i + 1)).grid(row=i + 1, column=0, padx=3, pady=2, sticky="w")
            for j, (k, w) in enumerate((("name", 12), ("a", 11), ("c", 14))):
                e = ttk.Entry(tbl, textvariable=self._var("%s%d" % (k, i)), width=w)
                e.grid(row=i + 1, column=j + 1, padx=3, pady=2)
                self.v["%s%d" % (k, i)].trace_add("write", lambda *a: self._avg())
                if k == "c":
                    self.c_entries.append(e)
        ttk.Label(box1, text="Leave Material 2 and 3 empty if you do not need them. The lattice constants are averaged.",
                  foreground="#555", wraplength=430, justify="left").pack(anchor="w")
        self.avg_text = tk.StringVar()
        ttk.Label(box1, textvariable=self.avg_text, foreground="#0b3d91", font=(UI_FONT, 10, "bold"),
                  wraplength=430, justify="left").pack(anchor="w", pady=(6, 0))

        box2 = ttk.LabelFrame(left, text="2. Shape and size", padding=(10, 6))
        box2.pack(fill="x", pady=(0, 8))
        g = ttk.Frame(box2)
        g.pack(fill="x")
        ttk.Label(g, text="Shape").grid(row=0, column=0, sticky="w", pady=2)
        c1 = ttk.Combobox(g, textvariable=self._var("shape", "Rectangle"), values=["Cylinder", "Sphere", "Rectangle"],
                          state="readonly", width=16)
        c1.grid(row=0, column=1, padx=8, pady=2, sticky="w")
        ttk.Label(g, text="What to do").grid(row=1, column=0, sticky="w", pady=2)
        c2 = ttk.Combobox(g, textvariable=self._var("mode", "Dimensions -> atoms"),
                          values=["Dimensions -> atoms", "Area -> sizes"], state="readonly", width=20)
        c2.grid(row=1, column=1, padx=8, pady=2, sticky="w")
        for c in (c1, c2):
            c.bind("<<ComboboxSelected>>", lambda e: self._update())
        self.dim_frame = ttk.Frame(box2)
        self.dim_frame.pack(fill="x", pady=(8, 0))
        self.dim_rows = {}
        for r, key in enumerate(("x", "y", "z", "d", "area_opt", "atoms_opt", "ratios_dim")):
            lab = ttk.Label(self.dim_frame, text="")
            ent = ttk.Entry(self.dim_frame, textvariable=self._var(key), width=12)
            lab.grid(row=r, column=0, sticky="w", pady=2)
            ent.grid(row=r, column=1, padx=8, pady=2, sticky="w")
            self.dim_rows[key] = (lab, ent)
        self.v["ratios_dim"].set("5, 10, 15")
        self.area_frame = ttk.Frame(box2)
        ttk.Label(self.area_frame, text="Cross-section area (nm\u00b2)").grid(row=0, column=0, sticky="w", pady=2)
        ttk.Entry(self.area_frame, textvariable=self._var("area"), width=12).grid(row=0, column=1, padx=8, pady=2)
        self.ratio_lab = ttk.Label(self.area_frame, text="Length / width ratios to list")
        self.ratio_lab.grid(row=1, column=0, sticky="w", pady=2)
        ttk.Entry(self.area_frame, textvariable=self._var("ratios", "5, 10, 15"), width=12).grid(row=1, column=1, padx=8, pady=2)
        self.hint = tk.StringVar()
        ttk.Label(box2, textvariable=self.hint, foreground="#555", wraplength=430, justify="left").pack(anchor="w", pady=(8, 0))


    def _right(self):
        right = ttk.Frame(self.pane, padding=(6, 10, 12, 8))
        self.pane.add(right, weight=1)
        right.columnconfigure(0, weight=1)
        right.rowconfigure(0, weight=1)
        mono = ("Consolas", 10) if sys.platform.startswith("win") else ("Courier", 10)
        self.text = tk.Text(right, wrap="none", font=(UI_FONT, 11), state="disabled", relief="solid", borderwidth=1,
                            padx=14, pady=10, spacing1=2, spacing3=3)
        sy = ttk.Scrollbar(right, orient="vertical", command=self.text.yview)
        sx = ttk.Scrollbar(right, orient="horizontal", command=self.text.xview)
        self.text.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        self.text.grid(row=0, column=0, sticky="nsew")
        sy.grid(row=0, column=1, sticky="ns")
        sx.grid(row=1, column=0, sticky="ew")
        self.text.tag_configure("title", font=(UI_FONT, 15, "bold"), spacing3=8)
        self.text.tag_configure("head", font=(UI_FONT, 11, "bold"), foreground="#0b3d91", spacing1=12)
        self.text.tag_configure("big", font=(UI_FONT, 15, "bold"), foreground="#117a1f", spacing1=8, spacing3=6)
        self.text.tag_configure("note", foreground="#555")
        self.text.tag_configure("bad", foreground="#b3261e", font=(UI_FONT, 11, "bold"))
        self.text.tag_configure("mono", font=mono)
        self.text.tag_configure("best", font=mono + ("bold",), foreground="#117a1f")

    def _set(self, lines):
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        for t, tag in lines:
            self.text.insert("end", t + "\n", tag or ())
        self.text.configure(state="disabled")

    def _show_intro(self):
        self._set([("How to use", "title"),
                   ("1. Type the lattice constant a (nm) of your material(s). For 2 or 3 materials fill the next rows; they are averaged.", None),
                   ("2. Choose FCC, BCC or HCP, then the shape.", None),
                   ("3. 'Dimensions -> atoms': type whole numbers of unit cells and press Calculate.", None),
                   ("    You may also type a target area and leave W, H (or D) empty: the closest sizes are chosen for you.", None),
                   ("    'Area -> sizes': type the area and get several width / length options.", None),
                   ("", None), ("Try the two example buttons on the left. Full explanation: Help > Manual (F1).", "note")])

    # ---------------------------------------------------------------- state
    def _update(self):
        kind, shape, mode = self.v["lattice"].get(), self.v["shape"].get(), self.v["mode"].get()
        for e in self.c_entries:
            e.state(["!disabled"] if kind == "HCP" else ["disabled"])
        area = mode == "Area -> sizes"
        self.dim_frame.pack_forget()
        self.area_frame.pack_forget()
        if area:
            self.area_frame.pack(fill="x", pady=(8, 0))
            self.ratio_lab.configure(text="Length / width ratios to list" if shape != "Sphere" else "(a sphere has no length)")
            msg = "You get the 5 whole-cell sizes closest to this area, with lengths for each ratio. Sphere: area = great circle."
        else:
            self.dim_frame.pack(fill="x", pady=(8, 0))
            labels = {"Rectangle": {"x": "Width W (cells)", "y": "Height H (cells)", "z": "Length L (cells)"},
                      "Cylinder": {"d": "Diameter D (cells)", "z": "Length L (cells)"},
                      "Sphere": {"d": "Diameter D (cells)"}}[shape]
            labels["area_opt"] = "Target area, optional (nm\u00b2)" if shape != "Sphere" else "Target great-circle area, optional (nm\u00b2)"
            labels["atoms_opt"] = "Target number of atoms, optional"
            if shape != "Sphere":
                labels["ratios_dim"] = "Length / width ratios (if L empty)"
            for key, (lab, ent) in self.dim_rows.items():
                if key in labels:
                    lab.configure(text=labels[key])
                    lab.grid()
                    ent.grid()
                else:
                    lab.grid_remove()
                    ent.grid_remove()
            msg = ("Type whole numbers of unit cells (not nm). Optional: type EITHER a target area OR a target number of "
                   "atoms and leave %s empty to get the closest sizes. %s"
                   % ("D" if shape != "Rectangle" else "W and H",
                      "If L is empty too, the length is taken from the ratios." if shape != "Sphere" else ""))
        if kind == "HCP":
            msg += " HCP: W and D count cells of a, H counts cells of a\u00d7\u221a3, L counts cells of c."
        self.hint.set(msg)
        self._avg()

    def _lattice(self):
        kind = self.v["lattice"].get()
        a, c, names, errors = read_lattice(kind, [self.v["name%d" % i].get() for i in range(3)],
                                           [self.v["a%d" % i].get() for i in range(3)],
                                           [self.v["c%d" % i].get() for i in range(3)])
        return (make_lattice(kind, a, c), names, errors) if not errors else (None, names, errors)

    def _avg(self):
        lat, names, errors = self._lattice()
        if lat is None:
            self.avg_text.set("Averaged lattice: enter a valid lattice constant.")
            return
        t = "Averaged a = %.5f nm" % lat["a"]
        if lat["kind"] == "HCP":
            t += ",  c = %.5f nm" % lat["c"]
        t += "   |   %d atoms per unit cell" % lat["atoms"]
        if lat["n_mat"] > 1:
            t += "   |   mismatch %.1f %%" % lat["spread"]
        self.avg_text.set(t)

    def load_example(self, name):
        e = EXAMPLES[name]
        self.v["lattice"].set(e["lattice"])
        for i in range(3):
            self.v["name%d" % i].set(e["names"][i])
            self.v["a%d" % i].set(e["a"][i])
            self.v["c%d" % i].set(e["c"][i])
        for k in ("shape", "mode", "x", "y", "z", "d", "area_opt", "atoms_opt"):
            self.v[k].set(e.get(k, ""))
        self._update()
        self.calculate()

    # ---------------------------------------------------------------- calculate
    def calculate(self):
        lat, names, errors = self._lattice()
        shape, mode = self.v["shape"].get(), self.v["mode"].get()
        n, area, ratios, area_t, atoms_t = {}, None, [], None, None
        if mode == "Dimensions -> atoms":
            a_txt, t_txt = self.v["area_opt"].get().strip(), self.v["atoms_opt"].get().strip()
            if a_txt and t_txt:
                errors.append("Type either a target area or a target number of atoms, not both: they ask for different "
                              "sizes. Clear one of the two boxes.")
            area_t = read_area(a_txt, "Target area", errors) if a_txt else None
            atoms_t = read_count(t_txt, "Target number of atoms", errors) if t_txt else None
            has_target = bool(a_txt or t_txt)
            need = {"Rectangle": (("x", "Width W"), ("y", "Height H"), ("z", "Length L")),
                    "Cylinder": (("d", "Diameter D"), ("z", "Length L")), "Sphere": (("d", "Diameter D"),)}[shape]
            for key, label in need:
                if has_target and not self.v[key].get().strip():
                    n[key] = None                     # will be chosen from the target
                else:
                    n[key] = read_int(self.v[key].get(), label, errors)
            if has_target and shape != "Sphere" and n.get("z") is None:
                ratios = read_ratios(self.v["ratios_dim"].get(), errors)
        else:
            area = read_area(self.v["area"].get(), "Cross-section area", errors)
            if shape != "Sphere":
                ratios = read_ratios(self.v["ratios"].get(), errors)
        if errors:
            self.has_result = False
            self._set([("Please check these inputs", "title")] + [("\u2022 " + e, "bad") for e in errors])
            self.status.set("%d input problem(s): see the right side." % len(errors))
            messagebox.showerror("Please check these inputs", "\n\n".join(errors[:6]))
            return
        try:
            lines = self._report(lat, names, shape, mode, n, area, ratios, area_t, atoms_t)
        except Exception as e:                      # should not happen; show it instead of crashing
            messagebox.showerror("Calculation failed", "%s: %s" % (type(e).__name__, e))
            return
        self._set(lines)
        self.has_result = True
        self.status.set("Done.   (Save as TXT... or Ctrl+S to keep the results)")

    def _lat_lines(self, lat, names):
        return [("Lattice", "head"),
                ("%s   (%s)" % (lat["kind"], "-".join(names)), None),
                ("Averaged a = %.5f nm%s" % (lat["a"], ("     c = %.5f nm" % lat["c"]) if lat["kind"] == "HCP" else ""), None),
                ("Atoms per unit cell = %d%s" % (lat["atoms"], "   (cell a \u00d7 a\u221a3 \u00d7 c)" if lat["kind"] == "HCP" else ""), None),
                ("Cell lengths: %.5f \u00d7 %.5f \u00d7 %.5f nm" % (lat["lx"], lat["ly"], lat["lz"]), None)]

    def _area_check(self, lat, shape, n, r, area_t):
        diff = (r["area"] / area_t - 1.0) * 100.0
        out = [("Area check", "head"),
               ("Target area       = %.4f nm\u00b2" % area_t, None),
               ("Area of this size = %.4f nm\u00b2   (%+.2f %%)" % (r["area"], diff), None)]
        if abs(diff) < 0.005:
            out.append(("Exact match.", None))
        else:
            out.append(("An exact match is not possible with this size: W, H and D are whole cells, so the area can only "
                        "take certain values.", "note"))
        below, above = area_neighbours(lat, shape, area_t)
        if below:
            out.append(("Next smaller achievable area:  %.4f nm\u00b2   (%s)" % (below[0], below[1]), None))
        if above:
            out.append(("Next larger achievable area:   %.4f nm\u00b2   (%s)" % (above[0], above[1]), None))
        lx, ly = lat["lx"], lat["ly"]
        if shape == "Rectangle":
            out.append(("One more cell of width changes the area by %.4f nm\u00b2, one more cell of height by %.4f nm\u00b2."
                        % (lx * n["y"] * ly, n["x"] * lx * ly), "note"))
        else:
            d = n["d"]
            out.append(("One more cell of diameter changes the area by %.4f nm\u00b2."
                        % (math.pi / 4.0 * ((d + 1) ** 2 - d ** 2) * lx * lx), "note"))
        rows = area_options(lat, shape, area_t, [], 6, fixed_z=n.get("z"))
        hdr, body = table_lines(shape, rows)
        out += [("", None), ("Closest whole-cell sizes to the target area%s:" % (
            " (length L = %d cells)" % n["z"] if shape != "Sphere" else ""), "head"),
                (hdr, "best")] + [(l, "mono") for l in body]
        return out

    def _atoms_check(self, lat, shape, n, r, atoms_t, ratios, z_auto):
        diff = (r["atoms"] / float(atoms_t) - 1.0) * 100.0
        out = [("Atoms check", "head"),
               ("Target number of atoms = %s" % fmt(atoms_t), None),
               ("This size gives        = %s   (%+d atoms, %+.2f %%)" % (fmt(r["atoms"]), r["atoms"] - atoms_t, diff), None)]
        rows = atoms_candidates(lat, shape, atoms_t, ratios, None if z_auto else n.get("z"))
        if r["atoms"] == atoms_t:
            out.append(("Exact match.", None))
        else:
            out.append(("An exact match is not possible with this size: the sizes are whole cells, so the number of atoms "
                        "can only take certain values.", "note"))
            below, above = atoms_neighbours(rows, atoms_t)
            if below:
                out.append(("Next smaller achievable number:  %s atoms   (%s)" % (fmt(below["atoms"]), desc_row(shape, below)), None))
            if above:
                out.append(("Next larger achievable number:   %s atoms   (%s)" % (fmt(above["atoms"]), desc_row(shape, above)), None))
        cell = lat["atoms"]
        if shape == "Rectangle":
            if z_auto:
                out.append(("Atoms = W x H x L x %d (cells x atoms per cell)." % cell, "note"))
            else:
                out.append(("With L = %d cells and %d atoms per cell the atom number of a rectangle is W x H x %d, so only "
                            "multiples of %d are possible (only cross-sections with sides within a factor of 2 are listed)."
                            % (n["z"], cell, n["z"] * cell, n["z"] * cell), "note"))
        elif shape == "Cylinder":
            lx = lat["lx"]
            per = cylinder_atoms_per_cell_layer(lat, n["d"] * lx)
            per2 = cylinder_atoms_per_cell_layer(lat, (n["d"] + 1) * lx)
            out.append(("At D = %d cells one cell of length holds %d atoms: one more cell of length adds %d atoms, one more "
                        "cell of diameter adds about %s atoms." % (n["d"], per, per, fmt((per2 - per) * n["z"])), "note"))
        else:
            step = sphere_atoms(lat, (n["d"] + 1) * lat["lx"]) - r["atoms"]
            out.append(("One more cell of diameter adds about %s atoms." % fmt(step), "note"))
        top = rows[:9 if z_auto else 6]
        hdr, body = table_lines(shape, top, key="adiff", per_row=True)
        out += [("", None), ("Closest whole-cell sizes to the target number of atoms ('Diff %%' = difference in atoms)%s:" % (
            "; lengths from the L / width ratios" if z_auto else " (length L = %d cells)" % n.get("z", 0) if shape != "Sphere" else ""), "head"),
                (hdr, "best")] + [(l, "mono") for l in body]
        return out

    def _report(self, lat, names, shape, mode, n, area, ratios, area_t=None, atoms_t=None):
        if mode == "Dimensions -> atoms":
            notes, z_auto = ([], False)
            if area_t is not None or atoms_t is not None:
                notes, z_auto = fill_sizes(lat, shape, n, area_t, atoms_t, ratios)
            r = calc_dimensions(lat, shape, n)
            out = [("Result: %s" % shape, "title")]
            for t in notes:
                out.append((t, "note"))
            if shape == "Rectangle":
                out += [("Width W :  %d cells = %.4f nm" % (n["x"], r["w"]), None),
                        ("Height H :  %d cells = %.4f nm" % (n["y"], r["h"]), None),
                        ("Length L :  %d cells = %.4f nm" % (n["z"], r["L"]), None),
                        ("Cross-section area = %.4f nm\u00b2" % r["area"], None),
                        ("Slenderness L / smaller side = %.2f" % r["slender"], None)]
            elif shape == "Cylinder":
                out += [("Diameter D :  %d cells = %.4f nm" % (n["d"], r["D"]), None),
                        ("Length L :  %d cells = %.4f nm" % (n["z"], r["L"]), None),
                        ("Cross-section area = %.4f nm\u00b2" % r["area"], None),
                        ("Slenderness L / D = %.2f" % r["slender"], None)]
            else:
                out += [("Diameter D :  %d cells = %.4f nm" % (n["d"], r["D"]), None),
                        ("Great-circle area = %.4f nm\u00b2" % r["area"], None),
                        ("Volume = %.4f nm\u00b3" % r["vol"], None)]
            out += [("NUMBER OF ATOMS = %s" % fmt(r["atoms"]), "big"), ("(%s)" % r["how"], "note")]
            if area_t is not None:
                out += self._area_check(lat, shape, n, r, area_t)
            if atoms_t is not None:
                out += self._atoms_check(lat, shape, n, r, atoms_t, ratios, z_auto)
            out += self._lat_lines(lat, names)
            if shape != "Rectangle":
                out += [("", None), ("Cylinder and sphere atoms are counted exactly, atom by atom, inside the circle / sphere.", "note")]
            return out
        out = [("Suitable sizes for area %.4f nm\u00b2 : %s" % (area, shape), "title")]
        rows = area_options(lat, shape, area, ratios)
        hdr, body = table_lines(shape, rows)
        out += [(hdr, "best")] + [(l, "mono") for l in body]
        out += [("", None), ("Option 1 is the closest to your area. 'Diff %' is how far its area is from the target. "
                             "Every size is a whole number of unit cells.", "note")]
        if shape != "Sphere":
            out.append(("L/%s is the length divided by the %s; lengths are rounded to whole cells." % (
                "D" if shape == "Cylinder" else "W", "diameter" if shape == "Cylinder" else "smaller side"), "note"))
        out += self._lat_lines(lat, names)
        return out

    def _txt_content(self):
        body = self.text.get("1.0", "end").rstrip() + "\n"
        head = "%s %s - results\nSaved: %s\n%s\n\n" % (TITLE, VERSION, time.strftime("%Y-%m-%d %H:%M"), "=" * 60)
        foot = "\n%s\nCopyright (C) %s %s. Free software, GNU General Public License v3 or later.\n" % ("-" * 60, YEAR, AUTHOR)
        return head + body + foot

    @staticmethod
    def _write_txt(path, content):
        with open(path, "w", encoding="utf-8-sig", newline="\r\n") as f:    # opens correctly in Windows Notepad
            f.write(content)

    def save_txt(self):
        if not self.has_result:
            messagebox.showinfo("Nothing to save", "There are no results yet. Fill in the form, press Calculate, then save.")
            return
        content = self._txt_content()
        if on_nanohub():
            # nanoHUB: no file dialog (it would show the remote machine). Save into the results folder that the
            # file-transfer window shows; the user then selects the file there and clicks Download.
            try:
                folder, transfer = nanohub_results_dir()
                name = "nanowire_results_%s.txt" % time.strftime("%Y%m%d_%H%M%S")
                path = os.path.join(folder, name)
                self._write_txt(path, content)
            except OSError as e:
                messagebox.showerror("Save failed", "The file could not be saved:\n%s" % e)
                return
            if transfer:
                self.status.set("Saved %s.  In the file-transfer window select it and click Download." % name)
            else:
                self.status.set("Saved %s (the transfer folder was not available, so it is in %s)." % (name, folder))
            return
        path = filedialog.asksaveasfilename(
            title="Save results as a text file", defaultextension=".txt", initialfile="nanowire_results.txt",
            filetypes=[("Text file", "*.txt"), ("All files", "*.*")])
        if not path:
            return
        try:
            self._write_txt(path, content)
        except OSError as e:
            messagebox.showerror("Save failed", "The file could not be saved:\n%s" % e)
            return
        self.status.set("Results saved to %s" % path)

    def copy(self):
        self.clipboard_clear()
        self.clipboard_append(self.text.get("1.0", "end"))
        self.status.set("Results copied to the clipboard.")

    # ---------------------------------------------------------------- help
    def on_about(self):
        messagebox.showinfo("About", ABOUT_TEXT)

    def on_license(self):
        win = tk.Toplevel(self)
        win.title("License - %s" % TITLE)
        win.geometry(fit_geometry(win, 820, 560))
        win.bind("<Escape>", lambda e: win.destroy())
        sb = ttk.Scrollbar(win, orient="vertical")
        txt = tk.Text(win, wrap="word", font=(UI_FONT, 10), padx=14, pady=10, yscrollcommand=sb.set)
        sb.configure(command=txt.yview)
        sb.pack(side="right", fill="y")
        txt.pack(side="left", fill="both", expand=True)
        full = read_license_file()
        txt.insert("end", LICENSE_NOTICE)
        txt.insert("end", "\n" + "-" * 70 + "\n\n" + (full if full else
                   "The full license text is in the file LICENSE that comes with the program, and at "
                   "https://www.gnu.org/licenses/gpl-3.0.html\n"))
        txt.configure(state="disabled")

    def on_manual(self, event=None):
        old = getattr(self, "manual_win", None)
        if old is not None and old.winfo_exists():
            old.lift()
            old.focus_force()
            return
        win = tk.Toplevel(self)
        win.title("Manual - %s" % TITLE)
        win.geometry(fit_geometry(win, 1000, 720))
        self.manual_win = win
        win.columnconfigure(1, weight=1)
        win.rowconfigure(0, weight=1)
        win.bind("<Escape>", lambda e: win.destroy())
        mono = ("Consolas", 10) if sys.platform.startswith("win") else ("Courier", 10)
        toc = tk.Listbox(win, width=30, exportselection=False, font=(UI_FONT, 10), activestyle="none")
        toc.grid(row=0, column=0, sticky="ns", padx=(8, 0), pady=8)
        txt = tk.Text(win, wrap="word", padx=16, pady=10, font=(UI_FONT, 10), cursor="arrow", spacing1=2, spacing3=3)
        sb = ttk.Scrollbar(win, orient="vertical", command=txt.yview)
        txt.configure(yscrollcommand=sb.set)
        txt.grid(row=0, column=1, sticky="nsew", pady=8)
        sb.grid(row=0, column=2, sticky="ns", pady=8, padx=(0, 4))
        txt.tag_configure("h1", font=(UI_FONT, 19, "bold"), spacing1=4, spacing3=2)
        txt.tag_configure("sub", font=(UI_FONT, 11, "italic"), foreground="#444", spacing3=10)
        txt.tag_configure("h2", font=(UI_FONT, 14, "bold"), spacing1=16, spacing3=6, foreground="#0b3d91")
        txt.tag_configure("h3", font=(UI_FONT, 11, "bold"), spacing1=10, spacing3=3)
        txt.tag_configure("bullet", lmargin1=22, lmargin2=38, spacing3=2)
        txt.tag_configure("mono", font=mono, background="#f1f1f1", lmargin1=18, lmargin2=18, spacing1=0, spacing3=0)
        marks = []
        lines = MANUAL_TEXT.split("\n")
        i = 0
        while i < len(lines):
            ln = lines[i]
            if ln.startswith("```"):
                j = i + 1
                code = []
                while j < len(lines) and not lines[j].startswith("```"):
                    code.append(lines[j])
                    j += 1
                txt.insert("end", "\n".join(code) + "\n", "mono")
                i = j + 1
                continue
            if ln.startswith("# "):
                txt.insert("end", ln[2:] + "\n", "h1")
                if i + 2 < len(lines) and lines[i + 2].strip():
                    txt.insert("end", lines[i + 2].replace("`", "") + "\n", "sub")
                    i += 2
            elif ln.startswith("## "):
                name = "sec%d" % len(marks)
                txt.mark_set(name, "end-1c")
                txt.mark_gravity(name, "left")
                marks.append(name)
                toc.insert("end", ln[3:])
                txt.insert("end", ln[3:] + "\n", "h2")
            elif ln.startswith("### "):
                txt.insert("end", ln[4:] + "\n", "h3")
            elif ln.startswith("- "):
                txt.insert("end", "\u2022  " + ln[2:].replace("`", "") + "\n", "bullet")
            elif ln.startswith("|"):
                rows = []
                while i < len(lines) and lines[i].startswith("|"):
                    cells = [c.strip().replace("`", "") for c in lines[i].strip("|").split("|")]
                    if not all(set(c) <= set("-: ") for c in cells):
                        rows.append(cells)
                    i += 1
                widths = [max(len(r[k]) for r in rows if k < len(r)) for k in range(max(len(r) for r in rows))]
                for r in rows:
                    txt.insert("end", "  ".join(c.ljust(widths[k]) for k, c in enumerate(r)).rstrip() + "\n", "mono")
                continue
            elif ln.strip():
                para = [ln.replace("`", "")]
                while i + 1 < len(lines) and lines[i + 1].strip() and not lines[i + 1].startswith(("#", "- ", "|", "```")):
                    i += 1
                    para.append(lines[i].replace("`", ""))
                txt.insert("end", " ".join(para) + "\n")
            i += 1
        txt.configure(state="disabled")
        toc.bind("<<ListboxSelect>>", lambda e: txt.yview(marks[toc.curselection()[0]]) if toc.curselection() else None)


# =====================================================================================
# self-test and start
# =====================================================================================
def selftest():
    ok = True

    def check(name, cond):
        nonlocal ok
        ok = ok and cond
        print("[%s] %s" % ("PASS" if cond else "FAIL", name))

    cu = make_lattice("FCC", [0.3615])
    check("FCC rectangle 10 x 15 x 100 cells = 60,000 atoms", calc_dimensions(cu, "Rectangle", dict(x=10, y=15, z=100))["atoms"] == 60000)
    check("BCC rectangle 2 x 3 x 4 cells = 48 atoms", calc_dimensions(make_lattice("BCC", [0.2866]), "Rectangle", dict(x=2, y=3, z=4))["atoms"] == 48)
    check("HCP rectangle 1 x 1 x 1 cell = 4 atoms", calc_dimensions(make_lattice("HCP", [0.2507], [0.4070]), "Rectangle", dict(x=1, y=1, z=1))["atoms"] == 4)
    cuni = make_lattice("FCC", [0.3615, 0.3524])
    check("average of Cu and Ni = 0.35695 nm", abs(cuni["a"] - 0.35695) < 1e-12)
    check("Cu-Ni cylinder D=16, L=100 cells = 79,700 atoms", calc_dimensions(cuni, "Cylinder", dict(d=16, z=100))["atoms"] == 79700)
    check("Cu-Ni sphere D=20 cells = 16,644 atoms", calc_dimensions(cuni, "Sphere", dict(d=20))["atoms"] == 16644)
    for kind, a_, c_ in (("FCC", [.36], None), ("BCC", [.30], None), ("HCP", [.2951], [.4683])):
        lat = make_lattice(kind, a_, c_)
        D = 6 * lat["lx"]
        nx, ny, nz, cx, cy, cz = _frame(lat, D)
        s = 0
        for fx, fy, fz in lat["basis"]:
            for i in range(nx + 1):
                for j in range(ny + 1):
                    for k in range(nz + 1):
                        x, y, z = (i + fx) * lat["lx"], (j + fy) * lat["ly"], (k + fz) * lat["lz"]
                        if x > nx * lat["lx"] + EPS or y > ny * lat["ly"] + EPS or z > nz * lat["lz"] + EPS:
                            continue
                        if (x - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2 <= (D / 2) ** 2 + EPS:
                            s += 1
        check("%s sphere count equals brute force (%d atoms)" % (kind, s), sphere_atoms(lat, D) == s)
    for shape in ("Cylinder", "Sphere", "Rectangle"):
        check("area mode gives options for %s" % shape, len(area_options(cu, shape, 20.0, [5, 10, 15])) >= 5)
    # area option inside 'Dimensions -> atoms'
    n = dict(x=None, y=None, z=100)
    choose_from_area(cu, "Rectangle", 20.0, n)
    best = min(abs(a * cu["lx"] * b * cu["lx"] - 20.0) for a in range(1, 40) for b in range(1, a + 1) if max(a, b) / min(a, b) <= 2)
    check("target area 20 nm2 picks the closest whole-cell rectangle", abs(n["x"] * n["y"] * cu["lx"] ** 2 - 20.0) - best < 1e-9)
    n = dict(x=12, y=None, z=50)
    choose_from_area(cu, "Rectangle", 20.0, n)
    h_best = min(range(1, 60), key=lambda k: abs(12 * k * cu["lx"] ** 2 - 20.0))
    check("W = 12 and target area chooses the best H (%d)" % n["y"], n["y"] == h_best)
    below, above = area_neighbours(cu, "Cylinder", 25.0)
    check("neighbouring areas bracket the target", below[0] <= 25.0 <= above[0])
    # target number of atoms
    rows = atoms_candidates(cu, "Rectangle", 40000, [5, 10, 15], fixed_z=100)
    check("target 40,000 atoms, L = 100 cells: exact 10 x 10 rectangle found", rows[0]["atoms"] == 40000 and (rows[0]["x"], rows[0]["y"]) == (10, 10))
    rows = atoms_candidates(cu, "Rectangle", 50001, [5, 10, 15], fixed_z=100)
    below, above = atoms_neighbours(rows, 50001)
    check("target 50,001 atoms is impossible: neighbours bracket it and are multiples of 400",
          rows[0]["atoms"] != 50001 and below["atoms"] < 50001 < above["atoms"] and below["atoms"] % 400 == 0 and above["atoms"] % 400 == 0)
    check("target 79,700 Cu-Ni cylinder, L = 100: D = 16 exact", atoms_candidates(cuni, "Cylinder", 79700, [], fixed_z=100)[0]["d"] == 16)
    check("target 16,644 Cu-Ni sphere: D = 20 exact", atoms_candidates(cuni, "Sphere", 16644, [])[0]["d"] == 20)
    for kind, a_, c_ in (("FCC", [.3615], None), ("BCC", [.2866], None), ("HCP", [.2951], [.4683])):
        lat = make_lattice(kind, a_, c_)
        good = True
        for shape in ("Rectangle", "Cylinder", "Sphere"):
            for r in atoms_candidates(lat, shape, 30000, [5, 10, 15])[:8]:
                nn = {k: r[k] for k in ("x", "y", "z", "d") if k in r}
                good = good and calc_dimensions(lat, shape, nn)["atoms"] == r["atoms"]
        check("%s: option atom numbers agree with the direct calculation (all shapes)" % kind, good)
    n = dict(x=None, y=None, z=None)
    notes, z_auto = fill_sizes(cu, "Rectangle", n, None, 40000, [5, 10, 15])
    check("atoms target with L empty fills W, H and L", None not in n.values() and z_auto and
          calc_dimensions(cu, "Rectangle", n)["atoms"] == atoms_candidates(cu, "Rectangle", 40000, [5, 10, 15])[0]["atoms"])
    n = dict(x=12, y=None, z=100)
    fill_sizes(cu, "Rectangle", n, None, 40000, [5, 10, 15])
    check("W = 12 typed with an atom target: H chosen (%d)" % n["y"], n["x"] == 12 and n["y"] >= 1)
    n = dict(x=None, y=None, z=None)
    fill_sizes(cu, "Rectangle", n, 20.0, None, [5, 10, 15])
    check("area target with L empty also fills the length", None not in n.values())
    errs = []
    read_count("12.5", "Target number of atoms", errs)
    read_ratios("a, b", errs)
    check("bad atom target and ratios are reported", len(errs) == 2 and "Target number of atoms" in errs[0])
    errs = []
    read_int("10.5", "Width W", errs)
    read_int("abc", "Length L", errs)
    read_area("-3", "Target area", errs)
    check("bad inputs are reported with the input name", len(errs) == 3 and "Width W" in errs[0] and "10 or 11" in errs[0] and "Target area" in errs[2])
    # nanoHUB: the results folder rule (SESSIONDIR .../sessions/N -> .../results/N) and a real file written there
    import shutil
    import tempfile
    saved = {k: os.environ.get(k) for k in ("SESSIONDIR", "HOME")}
    tmp = tempfile.mkdtemp()
    try:
        os.environ.pop("SESSIONDIR", None)
        check("outside nanoHUB the program is not in nanoHUB mode", not on_nanohub())
        os.environ["SESSIONDIR"] = os.path.join(tmp, "sessions", "1234")
        folder, transfer = nanohub_results_dir()
        check("nanoHUB: SESSIONDIR .../sessions/1234 gives the transfer folder .../results/1234",
              on_nanohub() and transfer and folder == os.path.join(tmp, "results", "1234") and os.path.isdir(folder))
        App._write_txt(os.path.join(folder, "t.txt"), "a\nb\n")
        with open(os.path.join(folder, "t.txt"), "rb") as f:
            check("a results file can be written there (Notepad-friendly: BOM and Windows line ends)",
                  f.read() == b"\xef\xbb\xbfa\r\nb\r\n")
        os.environ["SESSIONDIR"] = os.path.join(tmp, "plain")
        folder, transfer = nanohub_results_dir()
        check("SESSIONDIR without 'sessions' is used as it is and is not called a transfer folder", not transfer and os.path.isdir(folder))
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(tmp, ignore_errors=True)
    # license: GNU GPL, not MIT
    all_text = ABOUT_TEXT + LICENSE_NOTICE + MANUAL_TEXT + (__doc__ or "")
    check("license texts say GNU General Public License", "GNU General Public License" in LICENSE_NOTICE and "GNU General Public License" in ABOUT_TEXT)
    check("no text still says MIT License", ("MIT" + " License") not in all_text)
    full = read_license_file()
    check("LICENSE (if present next to the program) is the GNU GPL text", full is None or "GNU GENERAL PUBLIC LICENSE" in full[:300])
    print("\nALL CHECKS PASSED" if ok else "\nSOME CHECKS FAILED")
    return 0 if ok else 1


def main():
    if len(sys.argv) > 1 and sys.argv[1] in ("selftest", "--selftest"):
        sys.exit(selftest())
    if tk is None:
        print("Tkinter is not available. Install Python from python.org (it includes Tkinter), "
              "or run 'py Nanostructure_Properties_Atom_Calculator.py selftest' to test without a window.")
        return
    if sys.platform.startswith("win"):
        try:                                         # sharp (not blurry) text on Windows
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    App().mainloop()


if __name__ == "__main__":
    main()
