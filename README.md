# Nanostructure Properties & Atom Calculator

A small desktop program that plans the size of a nanowire or nanoparticle in whole unit cells. You type the lattice constant of 1 to 3 materials (they are averaged), choose FCC, BCC or HCP and a shape (cylinder, sphere, rectangle). It gives the sizes in nm, the cross-section area, the slenderness ratio and the exact number of atoms. It can also start from a target area or a target number of atoms and suggest the closest whole-cell sizes. It only calculates: it does not write structure files and does not run simulations.

Author: Md. Shabbir Rahman Siam. Free software under the GNU General Public License, version 3 or later (see `LICENSE`).

## Download and run

**Windows, no Python needed:** go to the [Releases](../../releases) page and download `Nanostructure_Properties_Atom_Calculator.exe`. Windows may show a "protected your PC" warning because the file is not code-signed: choose *More info -> Run anyway*.

**Any system with Python 3 (Windows, macOS, Linux):**

    python Nanostructure_Properties_Atom_Calculator.py

No packages are needed. Tkinter is needed for the window. It comes with Python on Windows and macOS; on Ubuntu/Debian install it with `sudo apt install python3-tk`.

The full manual is inside the program: **Help > Manual** (key F1).

## Checking the program

    python Nanostructure_Properties_Atom_Calculator.py selftest

runs the built-in checks (exact atom counts against generated atoms, the area and atom-number options, input messages, the nanoHUB folder rule, the license). It works without a window and also runs automatically on every push through GitHub Actions, together with a check of the nanoHUB launcher files.

## Running on nanoHUB

The repository follows the layout nanoHUB needs:

    middleware/invoke        launcher that nanoHUB runs (must be executable)
    bin/startsizecalc        starts the calculator inside the session results folder
    bin/startfilexfer        starts the file-transfer (download) window next to the tool
    Nanostructure_Properties_Atom_Calculator.py

How the download works: the launcher starts the program in the session's *results* folder and opens nanoHUB's `filexfer` window. In the program, **Save as TXT...** writes the results file into that folder without a file dialog (a dialog would only show the remote machine), and the user selects the file in the file-transfer window and clicks **Download**. The program finds the folder from `SESSIONDIR` (`sessions` -> `results`), never from a fixed path.

Notes for the maintainer:

- `-t nanostruct` in `middleware/invoke` must be the short name you registered for the tool on nanoHUB Forge. Change it if your registered name is different.
- If you ever rename the program file, change the `APP=` line in `bin/startsizecalc` too, and use a name without spaces or `&`. The launcher starts that exact file; if it is missing, no window appears. The `selftest` workflow checks this for you.
- The three launcher files must be executable in Git. On Windows (where Git has `core.filemode=false`) run, after `git add`:

      git update-index --chmod=+x middleware/invoke bin/startsizecalc bin/startfilexfer
      git ls-files -s middleware bin

  The listing must show `100755` for all three. The files must also have Unix (LF) line endings; `.gitattributes` takes care of that.
- After every push, use nanoFORGE's *I've committed new code* option to install the latest commit. A push alone does not update the installed test version.
- Close unused tool sessions before testing; nanoHUB allows three at a time.

## For the maintainer: publishing a new version

1. Update `VERSION` near the top of `Nanostructure_Properties_Atom_Calculator.py`, `version` in `CITATION.cff`, and add a line to `CHANGELOG.md`.
2. Commit, then tag and push the tag:

       git tag v1.4
       git push origin main --tags

3. GitHub Actions builds `Nanostructure_Properties_Atom_Calculator.exe` and attaches it to a new Release automatically.

## License

Copyright (C) 2026 Md. Shabbir Rahman Siam. This program is free software: you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later version. It is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY. If you share it, share it under the same license together with the source code and `LICENSE`.

## How to cite

See `CITATION.cff` (GitHub shows a "Cite this repository" button).
