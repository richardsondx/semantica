# Bindings

Read the [0.2 proof restrictions](INTEGRITY.md) before using these fields. Nonempty dependencies, unencoded assumptions and external domain restrictions prevent positive project verification.

Protocol: `semantica-binding/1`. Schema:
`schemas/binding.schema.json`. Loader and validator:
`semantica/binding.py` (`load_bindings`, `validate_binding`).

A binding links one existing Lean declaration to its intended
semantic interpretation. A binding is registration metadata. It
records the link, the source, and the expected scope. The binding
itself proves nothing. Verification runs later, through the route
the binding names.

## Every top-level field

| Field | Required | Meaning |
| --- | --- | --- |
| `protocol` | yes | The string `semantica-binding/1`. |
| `semantic_id` | yes | Stable identifier for this binding, unique inside the project. Reports, envelopes, and registries refer to a binding by this id. |
| `project_id` | yes | Identifier of the consumer project that owns the binding. |
| `project_revision` | yes | Exact revision of the consumer project, a commit or a version label. A certificate names the revision it was issued against. |
| `lean_module` | yes | The Lean module that contains the declaration, for example `Lease.Rules`. |
| `declaration` | yes | The fully qualified Lean declaration name, for example `Lease.Rules.eligibleTenant`. The workspace bridge resolves this exact declaration in the project Lake workspace. |
| `sources` | yes | A list of source entries, at least one. Each entry pins the text the interpretation rests on. See the source fields below. |
| `interpretation_bundle_id` | yes | Identifier of the interpretation bundle this binding belongs to. A bundle groups the source, the evidence spans, the premises, and any competing readings for one provision. |
| `route` | yes | One of `A`, `B`, or `C`. The routes are explained below. |
| `expected_scope` | yes | Requested scope for review. Only the exact formal statement is checked. |
| `reference_representation` | no | The declared reference meaning: SIR JSON, an expression string such as `age >= 18`, or a route C proposition object. Route A reads this field as its reference. Route C uses the object form, explained below. |
| `variable_mapping` | no | An object that maps source concepts to formal variables, for example `{"dose in milligrams": "dose"}`. Every concept the reference uses should appear here. |
| `domain` | no | An object holding declared domain restrictions for this binding, such as finite ranges for variables. |
| `assumptions` | no | A list of declared assumption strings. Assumptions appear in the certificate and in the result dimensions. |
| `dependencies` | no | A list of semantic identifiers this binding depends on. Cross-project dependencies use URN form, for example `urn:semantica:science-spec:dose-limit@r1`. |
| `adapter_id` | route B | Top-level identifier of the `SemanticTypeAdapter` this binding uses. Route B requires this field. |
| `adapter` | route B | The full adapter declaration object. Route B carries it inline. See the adapter fields below. |
| `native_theorem` | route C | The fully qualified name of the native Lean theorem. Route C requires this field. |

## Source entry fields

Each entry in `sources` has these fields:

| Field | Required | Meaning |
| --- | --- | --- |
| `source_id` | yes | Identifier of the source artifact inside the project. Prefer `semantic/sources/<source_id>/<revision>/<language>.txt`. A unique ID may use `semantic/sources/<source_id>.txt`. |
| `revision` | yes | The source revision the interpretation rests on. |
| `sha256` | no | Content hash of the source artifact, 64 lowercase hex characters. A changed hash makes stored envelopes stale. |
| `language` | no | Language of the source text, for example `en` or `fr`. |

## The three routes

Route A is automatic extraction. The workspace bridge builds the
consumer project in its own Lake environment, exports the named
declaration to SIR, and the SDK compares the export with
`reference_representation`. Route A suits thresholds, boolean
conditions, and supported arithmetic over the declared domain.

Route B is a proof-carrying adapter. The consumer supplies an
adapter that maps its own Lean types to a supported semantic
representation, plus a Lean proof that the mapping preserves a
declared proposition about the actual declaration.

Route C is a native Lean proof. The consumer states the reference
meaning as a Lean proposition and proves its relation to the
actual declaration. The verifier checks that the named theorem
proves the expected statement shape, inside the consumer
workspace, under the permitted axiom set.

## Route B fields, in place

The `adapter` object carries these fields:

| Field | Required | Meaning |
| --- | --- | --- |
| `adapter_id` | yes | Identifier of the adapter. It matches the top-level `adapter_id` field. |
| `target_declaration` | yes | The actual declaration the adapter is about. An adapter aimed at a wrapper declaration in place of the real one is rejected before Lean runs. |
| `binder` | yes | The Lean binder for the value the adapter encodes, for example `b : Spec.DoseBand`. It names the variable and its project type. |
| `preserved_proposition` | yes | The exact proposition the adapter proof establishes, written with the binder, for example `(Spec.encodeBand b = 0 ∨ Spec.encodeBand b = 1) ↔ Spec.bandAllowed b`. The verifier builds the expected statement from this field. |
| `proof_theorem` | yes | The fully qualified Lean theorem that proves `preserved_proposition` for the target declaration. |
| `preserves` | no | A list of plain-language statements naming each property the encoding preserves. These labels are annotations. The certificate covers the Lean proposition only. |
| `omits` | no | A list naming the information the encoding drops. Omitted information stays outside the certified scope and appears in the result as uncertified. |
| `restriction` | no | The domain restriction the adapter holds under, in plain words, for example doses in milligrams and patients of at least 20 kg. |
| `encode_declaration` | no | The fully qualified name of the encoding function, when the adapter uses one. |

A route B result certifies the preserved proposition only. It certifies nothing about the omitted fields.

## Route C fields, in place

A route C binding sets `native_theorem` to the theorem name. Its
`reference_representation` uses the object form:

```json
{
  "binder": "b : Spec.DoseBand",
  "proposition": "b = Spec.DoseBand.low ∨ b = Spec.DoseBand.standard",
  "relation": "iff",
  "target": "Spec.bandAllowed b"
}
```

- `binder` names the variable and its type.
- `proposition` states the reference meaning.
- `relation` states how the proposition connects to the target.
  The conformance consumers use `iff`.
- `target` applies the actual declaration to the binder.

The verifier constructs the expected statement from these fields
and checks that `native_theorem` proves it. A theorem that proves
`True`, or a theorem about a different proposition, fails this
check. A proof that rests on `sorry` fails the axiom gate. The
permitted axioms are `propext`, `Classical.choice`, and
`Quot.sound`.

## The two manifests

Consumer projects keep two binding manifests, and the split is
deliberate:

- `semantic/bindings.json` is the workflow manifest. It holds the
  route B and route C bindings. Its location is configured in
  `semantica.toml` under `[bindings] manifest`. A project may also
  split it into one JSON file per binding under
  `semantic/bindings/`.
- `semantic/bindings-route-a.json` holds the route A bindings.
  The conformance runner and SDK workspace-bridge scripts load
  this file directly and check each binding through the bridge.

`semantica discover`, `semantica check --changed`, and
`semantica report` read the workflow manifest. They list and check
the route B and route C bindings. Route A bindings stay out of
that workflow on purpose: the CLI workflow reports route A as
UNSUPPORTED, and the SDK bridge route performs the route A check.
A reader who lists a project with `discover` sees the workflow
bindings. The route A bindings appear in the second manifest,
beside the first.

## A minimal route A binding

```json
{
  "protocol": "semantica-binding/1",
  "semantic_id": "lease.eligibility",
  "project_id": "consumer-a-legal",
  "project_revision": "conf-1",
  "lean_module": "Lease.Rules",
  "declaration": "Lease.Rules.eligibleTenant",
  "sources": [
    {"source_id": "lease-eligibility", "revision": "1",
     "language": "en"}
  ],
  "interpretation_bundle_id": "lease-eligibility-bundle",
  "route": "A",
  "reference_representation": "age >= 18",
  "variable_mapping": {"age": "age"},
  "expected_scope": "tenant age eligibility only"
}
```

Validation runs through `load_bindings` or the schema. A manifest
that fails validation names each problem field. Validation checks
shape only. It confers no verdict.
