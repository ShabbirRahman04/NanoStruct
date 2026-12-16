# Changelog

## Unreleased (launcher fix)
- Fixed: the nanoHUB tool did not load. `bin/startsizecalc` still started `Nanowire_Size_Calculator.py` after the program file had been renamed, so no window ever opened.
- The program file is now `Nanostructure_Properties_Atom_Calculator.py` (no spaces or `&`), and `bin/startsizecalc` has an `APP=` line with that name. It stops with a clear message if the file is missing.
- The workflows (`selftest`, `release`) use the new name. `selftest` now also checks that the launcher starts a file that exists.
- Help > License reads the license text from `LICENSE` (the name GitHub uses) as well as `LICENSE.txt`.

## v1.4 (nanoHUB edition)
- License changed from MIT to the GNU General Public License, version 3 or later (`LICENSE.txt`; notice and full text in Help > License).
- nanoHUB: launcher files `middleware/invoke`, `bin/startsizecalc` and `bin/startfilexfer`. On nanoHUB, Save as TXT writes into the session results folder and the file-transfer window downloads it to the user's computer.
- Window fits small screens and the nanoHUB viewer: window size follows the screen, form with vertical and horizontal scroll bars, draggable divider, mouse wheel also on Linux.
- Fonts and theme suit Linux. The Copy results button is hidden on nanoHUB (the clipboard of a remote session is not the user's).
- Calculations are unchanged.

## v1.3
- Save as TXT button (Ctrl+S).

## v1.2
- Optional target number of atoms in Dimensions -> atoms, with an Atoms check.

## v1.1
- Optional target area in Dimensions -> atoms, with an Area check. Built-in manual and license window.

## v1.0
- Cylinder, sphere and rectangle for FCC, BCC and HCP with averaged lattice constants; Area -> sizes mode; two examples.
