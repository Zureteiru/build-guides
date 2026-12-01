# Circuit build guides

Static site (GitHub Pages) with soldering and build guides for our milled single-sided boards.

- `index.html` lists the guides. Add one card per board.
- Each board has its own folder, for example `pressure-amp/index.html`, plus a `thumb.svg` for its card.
- Use relative links only (the site is served under `/build-guides/`).

The pressure amp guide is generated from its KiCad board by `pressure_amp/tools/gen_solder_guide.py`
(run `export_assembly_data.py` first with KiCad's Python). It writes straight into `pressure-amp/`.

The Impulse guide is generated the same way by `ImpactTest/tools/gen_solder_guide.py` (run its
`export_assembly_data.py` first). It writes straight into `impulse/`.
