# ProdGuard SQL - R4G sqlcmd option remediation review

**Recorded:** 2026-08-31 (America/New_York)

**Phase:** R4G - Stage 045 correction 1, offline structural remediation

**Starting commit:** `a8e92c7582816cc59fd5a4a74173b5cfdbcf8ac0`

**Disposition:** **COMPLETE (OFFLINE IMPLEMENTATION; LIVE CONFIRMATION PENDING)**

## Execution boundary

This correction changed only the runtime harness, its live command builder,
offline tests, and these remediation records. It did not invoke Docker, sqlcmd,
SQL Server, LocalDB, corpus T-SQL, or a model API. It did not modify cases,
contracts, fixtures, ground truth, the manifest, labels, product code, or the
retained R4E/R4G evidence, and it did not create `evals/frozen`.

## R4G-B01 retained evidence

The retained evidence root remains:

`artifacts/results/r4d-runtime-validation/run-82010961ed2c4a91b5efca89187d16db`

Command `cmd-000014-46b8236adf334638b322dd391142ce78`
identified ODBC sqlcmd 18.6.0002.1 Linux. Command
`cmd-000015-4c9b2ebc25644650acaaf212effbb951` used both
`-h -1` and `-y 0`, exited 1 with zero stdout bytes, and retained:

```text
Sqlcmd: The -h and the -y 0 options are mutually exclusive.
```

The low-level result remains `PROCESS_EXIT_NONZERO`; orchestration remains
`AUTHENTICATION_FAILURE` at `10_authenticate`. No corpus SQL executed, and
cleanup retained zero validation residue. No retained evidence was rewritten.

## Implemented structural remediation

Header suppression is still explicit. `FutureCommandFactory.SQLCMD_SNAPSHOT_OPTIONS`
contains `-h -1` and `-w 65535`, but no `-y`. The existing `-P`, `-W`,
and `-Y` prohibitions remain.

The live adapter no longer owns a second option list.
`FutureCommandFactory.sqlcmd_options(database)` derives the fixed or
`master` database variant from `SQLCMD_SNAPSHOT_OPTIONS`, and
`ConcreteProductionAdapter._sqlcmd_argv` expands that shared result. The
factory snapshot and submitted-script builders use the same method.

The snapshot query now:

- retains `FOR JSON PATH, INCLUDE_NULL_VALUES`;
- converts JSON to `varbinary(max)`, then to an internal HEX
  `varchar(max)` accumulator;
- slices the HEX text, not the raw bytes, at zero-based offsets
  `0, 62, 124, ...`;
- inserts one begin sentinel row, bounded HEX rows, and one end sentinel row
  into an explicitly named table shape;
- selects only `[ProtocolRow]` and orders by the unique explicit
  `[ChunkOrdinal]`; and
- emits no `MAX` variable-width expression to sqlcmd.

The displayed SQL type is `varchar(62)`. Sixty-two HEX characters represent
31 bytes. The character count is even, so no chunk boundary can split a byte.
The odd 31-byte full-chunk span also makes removal of any full chunk leave an
odd UTF-16LE byte count; removal of the short final chunk truncates the JSON.
The 62-character row is below a conservative 80-column boundary and more than
1,000 times smaller than the retained `-w 65535` screen width. Both sentinel
strings also fit inside the same bound.

The internal `nvarchar(max)`, `varbinary(max)`, and HEX `varchar(max)`
values are retained only to construct the complete byte-exact payload. The
only selected transport column is bounded `varchar(62)`.

## Parser and evidence controls

`parse_snapshot_output` was not changed. The decode chain remains:

`HEX -> bytes -> UTF-16LE -> strict JSON`

The existing code still enforces one ordered sentinel pair, whitespace-only
surrounding output, the HEX-plus-whitespace alphabet, interior transport
whitespace removal, even HEX length, strict UTF-16LE, strict duplicate-key and
non-finite JSON rejection, and the fixed table shape. No semantic newline
normalization was added.

## Offline regression evidence

The canonical suite command was:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s .\evals\draft\validation\tests -p 'test_*.py' -v
```

It exited 0 with the actual footer:

```text
----------------------------------------------------------------------
Ran 136 tests in 153.143s
OK
```

The focused regressions prove:

- the shared and live option sets agree exactly, retain `-h -1`, omit
  `-y`, and cannot form the observed `-h` plus `-y 0` conflict;
- only bounded `varchar(62)` protocol rows are displayed, with explicit
  ordinal ordering and own-row sentinels;
- a multi-chunk payload reconstructs identical UTF-16LE bytes;
- every tested even HEX boundary reconstructs identical bytes and state;
- the offline-modeled SQL JSON shape preserves LF, CRLF, Unicode, and `[]`
  through chunking and strict parsing;
- removal of every individual payload chunk fails closed; and
- missing, duplicate, or reversed sentinels, invalid or odd-length HEX, and
  unexpected prefix or suffix output still fail closed.

The runtime self-check exited 0 with
`RUNTIME_HARNESS_SELF_CHECK: PASS`. The metadata validator exited 0 with
`DRAFT_CORPUS_STRUCTURE: PASS`, 25 schema-valid JSON/YAML documents, and
`FROZEN_CORPUS: NOT_CREATED`. The fixed-corpus digest remained
`1f5ac1add98afca7594daf2feb80a0316d5e18d9755a3ca105afbe611e1ed3e1`.
The retained R4G evidence remained 98 files with tree SHA-256
`6c72191ff1964779051b4e9a618faf384d94753812941ec8f32b512e7c715e5f`.

## Proven and still unproven

Proven offline:

- the incompatible argv pair is absent from both command paths;
- the live path derives options from the single shared definition;
- headers remain explicitly suppressed;
- displayed snapshot rows are bounded, byte-aligned, deterministic, and
  accepted by every existing strict decoder check;
- all required offline regressions and the complete suite pass; and
- protected corpus and retained-evidence boundaries remain unchanged.

Still unproven until a separately authorized live run:

- that the retained ODBC sqlcmd client renders every `varchar(62)` row in
  full, without client-specific padding, wrapping, or other formatting;
- that SQL Server accepts and executes the generated chunk query exactly as
  reasoned offline;
- that a live snapshot round-trips through SQL Server and sqlcmd byte-exact;
  and
- that authentication and the later scalar, server-identity, snapshot,
  submitted-script, and isolated-probe paths progress successfully.

The correction no longer depends on undocumented default header behavior
because `-h -1` remains present.

## R4G-B01 disposition

`R4G-B01 = REMEDIATED_OFFLINE_PENDING_AUTHORIZED_LIVE_CONFIRMATION`.

The structural blocker is closed for this offline stage. No live retry was
attempted or authorized.
