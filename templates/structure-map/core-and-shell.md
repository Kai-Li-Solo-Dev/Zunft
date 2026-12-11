# <Product Name> Structure Map (Template: Core & Thin Shell Service)

## 0. Usage
- **Who / when**: <who uses this service and what triggers each request>
- **With what**: <HTTP / Bot / CLI entry point, input/output payloads, storage>
- **Scale and bounds**: <expected concurrency, payload limits, retention>
- **What they value (ranked)**: 1. <top priority> 2. <second> 3. <third>
- **Out of scope**: <what this service deliberately does not handle>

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

## 3a. Deliberately accepted (wide on purpose)
- <Cases considered and accepted as-is because they stay visible to operators/users and do not silently break results within Usage.>

## 4. Units
1. domain_core (lang: python | deps: none): Core rule validation and state transitions (zero external I/O)
