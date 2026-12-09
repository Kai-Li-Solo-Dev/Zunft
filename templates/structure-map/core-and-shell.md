# <Product Name> Structure Map (Template: Core & Thin Shell Service)

## 1. Reference Structure
- Reference: Functional Core, Imperative Shell (domain rules completely decoupled from HTTP / DB / Bot adapters).
- What it buys: Business rules never depend on frameworks or databases; adapter changes stay isolated in the thin shell.

## 2. Current Structure
- Fresh project initialized; no implementation code yet.

## 3. Target Structure
- **Domain Core (`strict`)**: State machines, billing/validation rules, and aggregation — pure, reproducible, side-effect free.
- **Adapters / Shell (`shell`)**: Thin HTTP server, bot handlers, or SQLite I/O constrained by `[guard].shell`.
- **Prototypes (`sandbox`)**: Throwaway experiments under `scratch/`, never imported by core.
- **Seam Dry-Run**: External request -> `shell` normalizes to plain dict -> `domain_core.evaluate(payload)` -> returns action list -> `shell` persists and responds.

## 4. Units
1. domain_core (lang: python | deps: none): Core rule validation and state transitions (zero external I/O)
