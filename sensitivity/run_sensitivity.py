"""Run the Prompt 6 sensitivity analysis over the worked
bundles and write the recorded outputs.

Outputs, all generated from the bundle fixtures and the
declared variant data, with no hand editing:

- sensitivity/certificates/<interpretation_id>.json, one
  sensitivity certificate per worked bundle, in the
  canonical bytes semantica/sensitivity.py defines;
- sensitivity/RESULTS.md, the sensitivity report over the
  worked material.

Run from the repository root:

    python sensitivity/run_sensitivity.py

The tests regenerate both outputs in memory and compare
them byte for byte with the recorded files, so a stale
recording fails the suite.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from semantica.bundle_fixtures import all_bundles          # noqa: E402
from semantica.sensitivity import (analyze_bundle,          # noqa: E402
                                   certificate_bytes,
                                   load_declared_variants)

HERE = Path(__file__).resolve().parent


def build_certificates() -> list:
    declared = load_declared_variants()
    return [analyze_bundle(bundle, declared)
            for bundle in all_bundles()]


def _end(text: str) -> str:
    """A text as the end of a sentence: exactly one full
    stop."""
    return str(text).rstrip().rstrip(".") + "."


def _cap(text: str) -> str:
    """A text as the start of a sentence."""
    text = str(text)
    return text[:1].upper() + text[1:]


def _world_text(world) -> str:
    if world is None:
        return "none"
    parts = []
    for key in sorted(world):
        value = world[key]
        if isinstance(value, dict) and "fraction" in value:
            value = value["fraction"]
        parts.append(f"{key}={value}")
    return ", ".join(parts)


def _bundle_section(cert: dict) -> list:
    lines = []
    iid = cert["interpretation_id"]
    base = cert["baseline"]
    lines.append(f"## {iid}")
    lines.append("")
    lines.append(
        f"- Stability classification: "
        f"{cert['stability_classification']}.")
    reading_text = base["expression_reading"] or \
        "no named reading"
    governing_text = base["governing_reading"] or \
        "no reading"
    lines.append(
        f"- Baseline claim: the expression "
        f"{base['expression']}, read as "
        f"{reading_text}, claims the scope "
        f"{base['claimed_scope']}. The governing reading "
        f"at the bundle date is "
        f"{governing_text}. The supported scope "
        f"is {base['supported_scope']} "
        f"({base['scope_result']}).")
    controlling = [r for r in cert["premise_ranking"]
                   if r["removal_effect_level"] > 0]
    if controlling:
        for row in controlling:
            lines.append(
                f"- Controlling premise: {row['premise']}. "
                f"Removing it: {row['removal_effect']}.")
    else:
        lines.append(
            "- Controlling premises: none. Removing any "
            "single premise leaves the conclusion "
            "unchanged.")
    if cert["variants"]:
        for v in cert["variants"]:
            lines.append(
                f"- Variant {v['id']} "
                f"({v['dimension']}, {v['evidence_label']}): "
                f"{v['name']}. Basis: {_end(v['basis'])}")
    else:
        lines.append(
            "- Variants: none. The bundle declares no "
            "competing reading, and no declared variant "
            "data names this bundle.")
    for w in cert["witnesses"]:
        if w["separated"]:
            lines.append(
                f"- Witness, {w['a']} against {w['b']}: "
                f"the expressions part company "
                f"({w['kind']}). First separating world: "
                f"{_world_text(w['first_world'])}. "
                f"Smallest separating world: "
                f"{_world_text(w['smallest_world'])}. "
                f"{_end(w['scope'])}")
        else:
            lines.append(
                f"- Witness, {w['a']} against {w['b']}: "
                f"no separating world. {_cap(w['note'])} "
                f"{_end(w['scope'])}")
    canons = cert["canon_sensitivity"]
    if canons["applicable"]:
        lines.append(
            f"- Canons: the declared set "
            f"{canons['declared_canons']} selects "
            f"{canons['declared_set']['selected']}.")
        for name, alone in canons["each_alone"].items():
            lines.append(
                f"- Canon {name} applied alone selects "
                f"{alone['selected']}.")
        for name, without in canons["each_removed"].items():
            lines.append(
                f"- Canon {name} removed: the remaining "
                f"declared canons select "
                f"{without['selected']}.")
    else:
        lines.append(f"- Canons: not applicable. "
                     f"{_end(_cap(canons['reason']))}")
    prec = cert["precedent_sensitivity"]
    if prec["applicable"]:
        for row in prec["removals"]:
            lines.append(
                f"- Precedent {row['node']} removed: "
                f"{row['effect']}; the governing reading "
                f"after is "
                f"{row['after']['governing_reading']}.")
        for row in prec["replacements"]:
            lines.append(
                f"- Precedent {row['replaced_node']} "
                f"replaced by {row['alternative_node']}: "
                f"the governing reading after is "
                f"{row['after']['governing_reading']}.")
    else:
        lines.append(f"- Precedents: not applicable. "
                     f"{_end(_cap(prec['reason']))}")
    temporal = cert["temporal_sensitivity"]
    if temporal["applicable"]:
        for point in temporal["points"]:
            lines.append(
                f"- At {point['date']}: the governing "
                f"reading is "
                f"{point['governing_reading'] or 'no reading'}, "
                f"the supported scope is "
                f"{point['supported_scope']} "
                f"({point['scope_result']}).")
        if temporal["change_points"]:
            lines.append(
                f"- Temporal change points: "
                f"{', '.join(temporal['change_points'])}.")
        else:
            lines.append(
                "- Temporal change points: none in the "
                "declared dates.")
    else:
        lines.append(f"- Temporal: not applicable. "
                     f"{_end(_cap(temporal['reason']))}")
    for conflict in cert["conflicts"]:
        lines.append(
            f"- Conflict finding ({conflict['kind']}): "
            f"{_end(conflict['consequence'])}")
    if cert["evidence_gaps"]:
        for gap in cert["evidence_gaps"]:
            lines.append(
                f"- Evidence gap ({gap['kind']}, "
                f"{gap['item']}): {_end(gap['detail'])}")
    else:
        lines.append("- Evidence gaps: none recorded.")
    lines.append(
        f"- Certificate: sensitivity/certificates/"
        f"{iid}.json, id {cert['certificate_id']}.")
    lines.append("")
    return lines


def render_report(certificates: list) -> str:
    lines = [
        "# Sensitivity results: Prompt 6",
        "",
        "Generated by sensitivity/run_sensitivity.py from "
        "the worked interpretation bundles and "
        "sensitivity/declared_variants.json. Do not edit "
        "by hand; the tests compare this file byte for "
        "byte with a fresh generation.",
        "",
        "The engine measures how fragile each conclusion "
        "is. It reports which declared change moves a "
        "conclusion, which premise carries it, and where "
        "two readings first part company. It never picks "
        "a winner among defensible readings.",
        "",
        "Scope of every result below: the bundle's "
        "declared domain, declared readings, declared "
        "premises, declared canons, declared authority "
        "graph and declared dates. A witness search "
        "enumerates every world in the declared domain "
        "and decides separation inside that domain only.",
        "",
        "Dimensions the engine tests: precedent "
        "selection, grounding choice, canon selection and "
        "exception priority produced variants on this "
        "material. The definition, modality and "
        "quantifier scope dimensions produced none, "
        "because no worked bundle declares an alternative "
        "definition, modality reading or scope reading.",
        "",
    ]
    for cert in certificates:
        lines += _bundle_section(cert)
    return "\n".join(lines) + "\n"


def main() -> int:
    certificates = build_certificates()
    cert_dir = HERE / "certificates"
    cert_dir.mkdir(parents=True, exist_ok=True)
    for cert in certificates:
        path = cert_dir / f"{cert['interpretation_id']}.json"
        path.write_bytes(certificate_bytes(cert))
        print(f"wrote {path.relative_to(HERE.parent)}")
    report = render_report(certificates)
    (HERE / "RESULTS.md").write_text(report,
                                      encoding="utf-8")
    print(f"wrote {(HERE / 'RESULTS.md').relative_to(HERE.parent)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
