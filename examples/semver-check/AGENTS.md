# AGENTS.md — semver-check

- **Maintainer Gate 0 (REQUIRED — read `skills/structure-map/SKILL.md`)**: Before running `zunft architect`, complete all 3 steps in `structure_map.md`: (1) study a real, well-built peer product's layering and cite its source, (2) document the current structure, (3) align the target structure side-by-side and dry-run one real input down to entry-function granularity (confirming each function fits naturally under `<=25 lines, <=6 branches`). Unedited template placeholders are fail-closed blocked by `zunft architect`.
- This repository follows Zunft engineering discipline: all `units/<unit>/` modules must go through `check-prep` -> `architect` -> `check-design` -> `audit` -> `build-unit` -> `build`. Never hand-write unit implementation files.
- Check environment & progress with `zunft doctor` and `zunft status /home/kai/.gemini/antigravity-cli/scratch/zunft_fresh_test/products/semver-check`.
