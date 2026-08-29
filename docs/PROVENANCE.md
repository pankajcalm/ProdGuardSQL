# ProdGuard SQL provenance

**Recorded:** 2026-08-29 (America/New_York)  
**Scope:** repository state before any ProdGuard-specific implementation or
evaluation-corpus drafting

## Governing ProdGuard sources

ProdGuard-specific work is governed by:

1. `PRODGUARD_SPEC_V2_FINAL.md`
2. `IMPLEMENTATION_HANDOFF.md`
3. the user-designated official problem PDF,
   `micro1 - First Hackathon97ce7c5.pdf`

The generic frontier kit and its embedded templates do not override those
sources.

## Frontier kit import

The frontier kit was imported into this local workspace during the hackathon,
before any ProdGuard-specific implementation. The retained source archive is:

```text
File: frontier-kit.zip
SHA-256: 4F91FFC88E9A6F23C3F84B5B652D54D8DD3B253CABD59E56C1F93B1B2BF02D86
Observed file modified time: 2026-08-29 15:12:54 -04:00
Observed local archive creation time: 2026-08-29 16:07:38 -04:00
Observed extracted-directory creation time: 2026-08-29 16:10:47 -04:00
Import date recorded from local filesystem evidence: 2026-08-29
```

Before cleanup, the archive's 140 file entries matched the 140 extracted files
byte-for-byte. The archive is retained unchanged as source provenance.

The imported kit contained generic, problem-agnostic challenge scaffolding:

- documentation and submission templates;
- a generic agent interface, baseline agent, and advanced agent;
- a deterministic offline model stub;
- a generic evaluation runner and comparison report generator;
- an approval-gate abstraction and trajectory logger;
- 11 placeholder evaluation cases;
- generated sample baseline/advanced results;
- generated sample agent trajectories and pytest caches.

The generated sample results, trajectories, and caches were removed from the
extracted working tree before the first commit. Their source copies remain only
inside the unchanged ZIP. None of the generic cases, prompts, outputs, metrics,
or trajectories are ProdGuard evaluation evidence.

## Official problem PDF

```text
Local file: micro1 - First Hackathon97ce7c5.pdf
User-designated source: official micro1 First Hackathon problem PDF supplied in the project root
Download source from Windows attachment metadata: HostUrl host
  `uc.hackerearth.com`, with the matching PDF filename
Full HostUrl: intentionally not repeated in tracked provenance
PDF metadata title: micro1 - Hackathon Uno
Pages: 10
SHA-256: BE811A1D09EBEDEF2FC853544132B287924FD0F76D04301EA554B4C7E2D88FC4
PDF internal creation/modification metadata: 2026-08-27 02:56:01 -04:00
Observed file modified time: 2026-08-29 15:06:26 -04:00
Observed local file creation time: 2026-08-29 16:10:23 -04:00
```

The local PDF is branded and was fully reviewed during Phase 0A. Its embedded
PDF metadata has no source URL. Separate Windows attachment metadata identifies
`uc.hackerearth.com` as the download host and records the matching filename.
This supports download provenance but is not cryptographic authentication: the
PDF has no digital signature, attachments, or custom/XMP provenance metadata.

## What existed before the competition

No ProdGuard-specific code, evaluation case, label, prompt, fixture, result, or
trajectory is evidenced as existing before the competition.

The imported kit contains an embedded generic `docs/PRIOR_ART.md` template that
describes its scaffold as written before the problem statement was read. That is
an assertion inside the imported challenge-period material, not independently
verified evidence that the local kit predates the competition. This repository
therefore records the kit conservatively as **challenge-period imported
scaffolding**, not as pre-competition ProdGuard prior art.

Third-party tools and dependencies naturally existed before this project, but
they are external dependencies, not pre-competition ProdGuard work. Any later
competition-period work must be recorded in the changelog and build
trajectories rather than relabelled as prior art.

## Pre-implementation boundary

At this boundary:

- Git has been initialized locally;
- the Phase 0A preflight report and build trajectory exist;
- generic generated kit outputs have been removed from the extracted tree;
- no ProdGuard detector, parser, deterministic rule, baseline runner, analysis
  agent, sandbox executor, verifier, report generator, or UI exists;
- no ProdGuard evaluation case, contract, fixture, or label exists;
- no submitted SQL has been executed.

The first commit records this challenge-period scaffold and preflight boundary.
It must not be cited as a frozen evaluation-corpus commit.
