# AGENTS.md — DOSE

Project owner: Maurice (final authority). DOSE = Digital Organism
Simulation Environment (artificial life / genetic algorithm framework).

## DOSE-01 Genetic Foundation Assessment (2026-12-26)
- Assessment only; no implementation authorised. Scope: dose/genetic.py
  and directly invoked core modules. Excluded: dose_interpreters/,
  metabolism/, dossier.py, CLI modernisation, performance, new features.
- Report: Cuppa workspace dose-assessment/DOSE-01-genetic-foundation-assessment.md
- Key findings: deterministic truncated mutation counts, unreachable
  terminal bases, broken kmutate invert/duplicate/insert, mating uses
  genome[0] only and discards reciprocal product, population_constructor
  default crashes, no seeding, no tests.
- Preserve DOSE's original scientific model; scientific design
  questions (mutation model, inheritance, overlapping generations)
  need Maurice's explicit decisions before any correction.
- No commit/push without Maurice's explicit authorisation.

## DOSE-02 Genetic Model Specification (2026-12-26)
- Specification only; no implementation authorised. Report:
  dose-assessment/DOSE-02-genetic-model-specification.md
- Proposed: per-site Bernoulli mutation, substitution excluding
  original, exact structural semantics, corresponding-chromosome
  crossover, versioned legacy-2010 mode, seeded RNG.
- Decision register D1-D13: D1-D11 need Maurice's explicit approval;
  D13 pure defects. Do not implement before approval.

## DOSE-02A Decision Analysis (2026-12-26)
- Analysis only. Report: dose-assessment/DOSE-02A-decision-analysis.md
- Seven decisions D1-D7 analysed with cross-decision consistency;
  all defaults require Maurice's explicit approval. No implementation.

## DOSE-02B Architecture & Lifecycle (2026-12-26)
- Analysis only. Report: dose-assessment/DOSE-02B-architecture-lifecycle.md
- Key: identity-tagged chromosomes, structural rates per genome,
  G0/G(t) genome lifecycle states, two lifecycle strategies
  (population vs ecological), selection pressure location explicit
  (reverses 02A tournament default), mixed mutation unrestricted
  default, legacy-2010 compatibility matrix. Owner approval required.

## DOSE-02C Execution Verification (2026-12-26)
- Evidence only. Report: dose-assessment/DOSE-02C-execution-verification.md
- Verified: Ragaraja self-modification instructions 029/030/049 exist
  but non-functional as wired (string source + silent rollback;
  returned source discarded). Interpreter-state modification only.
- Ecological reproduction = Population step() embedded in cycle;
  generation double-tracked; step vs generation_step mutation order
  differs. Three-model compatibility matrix defined.

## DOSE-D01 + DOSE-02D Compatibility Baseline (2026-12-26)
- BINDING: backward behavioural compatibility mandatory; existing
  behaviour default; outcome-changing modifications explicit opt-in.
- Report: dose-assessment/DOSE-02D-compatibility-baseline.md
- Defect register DEF-01..14 classified Preserve/opt-in; seeded
  repeatability verified; regression suite specified, not implemented.

## DOSE-03 Compatibility Tests (2026-12-26)
- tests/test_compatibility.py: 19 unittest tests characterising
  current behaviour incl. defects (DOSE-D01). Run:
  python -m unittest discover -s tests -v
- No production source modified. Ecological/persistence tests
  deferred (need isolated fixtures; see DOSE-03 report).

## DOSE-04 Genetic Model Specification (2026-12-26)
- DOSE-03 formally accepted/closed (35 tests after R1/R2).
- Spec: dose-assessment/DOSE-04-genetic-model-specification.md
- Hybrid architecture proposed; owner decisions OD-1..OD-10 pending.
  No implementation authorised.

## DOSE-05 Genetic Model Layer (2026-12-26)
- dose/genetic_model.py: registry+resolver; absent config =>
  historical v1; invalid explicit config raises GeneticModelError,
  never silent fallback; resolution consumes no RNG.
- No historical genetic function modified. Alternative strategies
  NOT implemented. 45 tests total.
- Owner preference: resolver folded into dose/genetic.py (appended
  section); genetic_model.py removed. Historical functions unchanged.

## DOSE-05-R1 Routing (2026-12-26)
- sequential_simulator resolves genetic model first (Step 0);
  invalid config raises before simulation work; no RNG consumed.
- Direct APIs (mating/generation_step/step) remain historical,
  no global model state. Persistence via existing parameters
  table (genetic_model dict stored as string), no schema change.
- Explicit None / falsey sim_parameters rejected. 51 tests.

## DOSE-05-R2 Context + Persistence (2026-12-26)
- Resolved context retained as sim_parameters['genetic_model_context']
  through execution; historical dispatch = existing functions, no
  behavioural dispatch layer claimed.
- Dict parameters persist as JSON (existing schema); reconstruction
  parses genetic_model/context JSON, malformed raises; legacy DBs
  without records resolve historical. 55 tests, equivalence incl.
  final RNG state vs pre-DOSE-05 golden baseline.

## DOSE-05-R3 Baseline + R1 DB Compat (2026-12-26)
- Baseline executed separately (original genetic.py, seed 7):
  genomes/size/generation/final-RNG-hash identical to current.
  Note: cb50faa not in Cuppa clone; baseline was pre-DOSE-05
  source a0d6fa2, whose operators cb50faa preserved unchanged.
- R1 str(dict) records readable via ast.literal_eval; R2 JSON
  preferred; malformed/non-dict raises. JSON restricted to
  genetic_model/genetic_model_context keys. 59 tests.
