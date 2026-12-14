# Reviewing and replaying proofs in 0.2

The audit of revision 8b25b04 demonstrated false target attribution, acceptance of unproved snapshots, stale proof reuse, and unchecked units in assumptions. Regenerate workflow envelopes. The Lean proof record and envelope now use version 2. The existing binding, extension and snapshot input formats remain readable subject to stricter validation. This is a migration release with no new freeze.

## Which result applies?

|Operation|What the result covers|
|---|---|
|verify or verify_binding with text|The finite text comparison. Supplying a declaration name leaves its identity unchecked.|
|resolve_declaration and verify_expressions|The exported expression over the caller's domain. No proof of extraction fidelity or portable Lean certificate.|
|check --changed|Freshly checked Lean statement. Stored records never supply a verdict. Input hashes are change diagnostics.|
|report|Recorded fields and freshness diagnostics. Live dimensions remain unchecked. Reading a report never runs project code.|
|check_integrity|An unkeyed digest and any supplied inputs. No authentication or proof.|
|replay_envelope with a text certificate|Rechecks the text certificate and matches a plain SDK envelope, optionally pinned to the same source. Added scope, review or declaration claims are rejected.|
|replay_binding|Runs Lake in the caller-selected trusted workspace. Compares the entire regenerated positive envelope including the exact type, theorem, axiom closure, binding and workspace fingerprint.|

## Building the bound module

All three workspace routes ask Lake for the named module’s compiled file
with `lake query +Module.Name:olean @/`. This builds its imports even
when the module is outside the default targets. The default targets must
also succeed. Semantica checks that the first matching file on the Lake
import path resolves to the returned artifact. A build failure or path
mismatch stops verification. Route A with `build=False` asks Lake to
check the named target with `--no-build` and refuses outdated artifacts.

Keep the trusted workspace stable during verification. These checks rely
on Lake’s dependency tracking, the toolchain and the integrity of local
build products. Regenerate records created before this fix, especially
for libraries outside the default build.

## Migration steps

1. Validate the explicit binding protocol and adapter fields. Supply source text under semantic/sources/ID/REVISION/LANGUAGE.txt, with und for an unspecified language. A single unambiguous legacy source may use ID.txt. Pin SHA-256 for each language. A matching hash does not establish correct interpretation.
2. Keep assumptions, domain restrictions and dependencies visible. Unresolved dependency IDs prevent verification. The project SDK can replay individually pinned supporting proofs as described below. Nonempty external assumptions or domains are unsupported in the current proof workflow. Formalize restrictions in the Lean types or statement. Never drop a premise to obtain a positive status. A separate unconditional component proof can only establish its own narrower statement.
3. Use ordinary dotted Lean names and a binder group such as `x : Spec.Load` or `x y : Nat`. The checked body must be an equality, equivalence or implication. The target must be applied directly to the bound variables. An equality with the target application on the left can also be the target proposition. Route B checks for any named encoder applied to the variables on the other side. Lean verifies the declared relation. This does not establish injectivity, non-vacuity, preservation of omitted fields, or a match to a separate prose description.
4. Run `semantica check --changed --json`. Inspect each state and the exact statement recorded in scope. A missing proof or mismatch is insufficient evidence. A genuine refutation requires disproof. Rechecking can cost more than the old incremental cache.
5. Retain the trusted workspace, manifest, source snapshots, imported packages, Semantica release and toolchains. Use `semantica verify semantic/envelopes/ID.json --project .`. Review all project code before execution. A downloaded envelope cannot choose a project to execute. Legacy envelopes require reissuance.

For cross-project verification call `resolve_dependency(urn, snapshot_dir, trusted_project=reviewed_checkout)`. Without a matching independently selected binding and successful replay, the resolver stops at metadata. Check verified_statement for the precise formal result. Project labels alone do not authenticate authors or commit identities.

## Independent source and grounding

After registering providers as in [extension authoring](EXTENSION_AUTHORING.md), pass a digest from a separately reviewed snapshot. Use exact evidence spans with start, end and text or the full source string. The finite kernel checks every supplied premise and rival for unit consistency.

~~~python
result = project.verify_with_providers(
    registry, source_provider="loom-source", grounding_provider="loom-reading",
    source_id="rule", revision="1", sha256=reviewed_digest,
    candidate=candidate, domain=domain)
~~~

Method presence and dependency versions are checked during registration. Python providers run with the caller's privileges. Source selection, proposed readings and policy choices remain trusted inputs. New backends cannot award a verdict. The SDK does not automatically execute arbitrary policies, authority resolvers or proof formats.

## Pinned supporting proofs

The CLI continues to withhold verification for unresolved dependencies. For project bindings whose dependencies are versioned Semantica URNs, supply a local snapshot, independently selected trusted checkout and separately reviewed envelope ID for each URN.

~~~python
pins = {urn: (snapshot_dir, trusted_checkout, expected_envelope_id)}
record = project.check_binding(semantic_id, trusted_dependencies=pins)
ok, reasons = project.replay_binding(record, trusted_dependencies=pins)
~~~

The SDK replays each supporting proof, including its own dependencies. Missing, changed and cyclic pins block verification. The caller's project still proves its full theorem. Supporting statements are recorded separately. No logical implication, linguistic interpretation or authority follows from connecting the records.

## Comparison limits

The exporter rejects nonstandard arithmetic and ordering instances outside its supported set. The finite checker compares nested modalities structurally with their surrounding guards. It can reject equivalent rewrites that change that structure. Convert quantities into a common declared unit before constructing the domain. A numeric offset in a term does not change the declared unit. Multiple source documents are pinned as an ordered array of identities and individual digests. Regenerate previous project proofs before relying on these checks.
