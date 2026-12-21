# ui/

Frontend for mommy-points. Intended to be a responsive, mobile-first app
(see `docs/GoodGirlPointsDesign.txt`); the design suggests Vue, but the JS
framework has not been chosen yet.

This directory is a placeholder. No build tooling is scaffolded until the
framework is decided. When it is, plan for:

- a package manager lockfile checked into version control;
- `node_modules/` and build output ignored via the root `.gitignore`;
- the UI talking to the Django backend under `src/` (API shape TBD).
