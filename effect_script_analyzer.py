"""Conservative, non-executing analyzer for Coffee's Python effect recipes.

This module deliberately produces an analysis manifest, not executable CapCut
instructions. A later translator must opt into explicit, tested rules before
turning any observation into an editable scene layer.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
from typing import Any


ANALYZER_VERSION = "0.1.0"
SCHEMA_VERSION = "coffee.effect-analysis.v1"
DEFAULT_SCRIPT = Path(__file__).resolve().parent / "repos" / "claude-video-effects" / "scripts" / "fx.py"


def _dotted_name(node: ast.AST) -> str:
    parts: list[str] = []
    cur = node
    while isinstance(cur, ast.Attribute):
        parts.append(cur.attr)
        cur = cur.value
    if isinstance(cur, ast.Name):
        parts.append(cur.id)
    return ".".join(reversed(parts))


def _literal(node: ast.AST) -> Any:
    try:
        return ast.literal_eval(node)
    except (ValueError, TypeError):
        return None


_PRIMITIVE_PARAMETERS = {
    "place": ("context", "layer", "center_x", "center_y", "scale", "rotation", "alpha", "behind", "guard"),
    "comp": ("context", "layer", "x", "y", "alpha", "behind", "guard"),
    "camera": ("context", "zoom", "center_x", "center_y"),
    "face_cam": ("context", "zoom", "head_at"),
}


def _candidate_primitive(call: ast.Call, source: str) -> dict[str, Any] | None:
    name = _dotted_name(call.func)
    leaf = name.rsplit(".", 1)[-1]
    signature = _PRIMITIVE_PARAMETERS.get(leaf)
    if signature is None:
        return None
    params: dict[str, str] = {}
    for index, arg in enumerate(call.args):
        key = signature[index] if index < len(signature) else f"arg_{index + 1}"
        params[key] = ast.get_source_segment(source, arg) or "<expression unavailable>"
    for kw in call.keywords:
        if kw.arg:
            params[kw.arg] = ast.get_source_segment(source, kw.value) or "<expression unavailable>"
    return {
        "primitive": leaf,
        "candidate_kind": {
            "place": "image_layer_transform_candidate",
            "comp": "alpha_composite_candidate",
            "camera": "camera_transform_candidate",
            "face_cam": "face_targeted_camera_candidate",
        }[leaf],
        "recognition_rule": f"ast.call.{leaf}.v1",
        "parameters_as_source_expressions": params,
        "translation_status": "not_translated",
    }


def _call_semantics(name: str, call: ast.Call) -> list[str]:
    leaf = name.rsplit(".", 1)[-1].lower()
    semantics: list[str] = []
    if leaf == "place":
        semantics.extend(("image_or_raster_layer_candidate", "position_scale_rotation_alpha"))
    if leaf == "comp":
        semantics.append("alpha_composite")
    if leaf in {"camera", "face_cam"}:
        semantics.append("whole_frame_camera_transform")
    if leaf in {"card", "load_cards", "image", "open"} or name in {"Image.open", "Image.Image.open"}:
        semantics.append("image_asset_or_card_source")
    if leaf in {"text_img", "fit_text", "lines_fit", "text", "multiline_text"} or name.endswith(".text"):
        semantics.append("text_drawing_candidate")
    if leaf in {"new", "rrect", "shadowed", "draw", "ellipse", "rectangle", "polygon", "line", "rounded_rectangle"}:
        semantics.append("generated_raster_graphic")
    if leaf in {"ease_out", "ease_inout", "ease_back", "ramp", "fade", "pop", "clamp"}:
        semantics.append("time_or_value_curve_helper")
    if leaf in {"warpaffine", "warpperspective", "remap", "gaussianblur", "filter", "alpha_composite", "composite"}:
        semantics.append("pixel_or_raster_operation")
    if name.startswith(("cv2.", "np.")) or name in {"to_np", "grade", "vignette", "shift"}:
        semantics.append("custom_pixel_processing_candidate")

    keywords = {kw.arg: kw.value for kw in call.keywords if kw.arg}
    if "behind" in keywords:
        semantics.append("subject_occlusion_mode")
    if "guard" in keywords:
        semantics.append("face_occlusion_guard")
    return list(dict.fromkeys(semantics))


class _FunctionFacts(ast.NodeVisitor):
    def __init__(self, source: str, root: ast.AST) -> None:
        self.source = source
        self.root = root
        self.calls: list[dict[str, Any]] = []
        self.attributes: set[str] = set()
        self.control_flow: list[dict[str, Any]] = []

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        # Keep each function's facts separate. In particular, don't silently
        # merge nested setup() closures into the recipe's direct call list.
        if node is self.root:
            for statement in node.body:
                self.visit(statement)

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_Call(self, node: ast.Call) -> None:
        name = _dotted_name(node.func) or type(node.func).__name__
        expression = ast.get_source_segment(self.source, node) or name
        if len(expression) > 260:
            expression = expression[:257] + "..."
        self.calls.append({
            "name": name,
            "line": int(node.lineno),
            "column": int(node.col_offset + 1),
            "expression": expression,
            "semantics": _call_semantics(name, node),
            "candidate_primitive": _candidate_primitive(node, self.source),
        })
        self.generic_visit(node)

    def visit_If(self, node: ast.If) -> None:
        self.control_flow.append({"kind": "if", "line": int(node.lineno), "condition": ast.get_source_segment(self.source, node.test) or "<expression unavailable>"})
        self.generic_visit(node)

    def visit_For(self, node: ast.For) -> None:
        self.control_flow.append({"kind": "for", "line": int(node.lineno), "target": ast.get_source_segment(self.source, node.target) or "<expression unavailable>", "iterable": ast.get_source_segment(self.source, node.iter) or "<expression unavailable>"})
        self.generic_visit(node)

    def visit_While(self, node: ast.While) -> None:
        self.control_flow.append({"kind": "while", "line": int(node.lineno), "condition": ast.get_source_segment(self.source, node.test) or "<expression unavailable>"})
        self.generic_visit(node)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        dotted = _dotted_name(node)
        if dotted.startswith(("c.", "e.", "Image.", "ImageDraw.", "cv2.", "np.")):
            self.attributes.add(dotted)
        self.generic_visit(node)


def analyze_source(
    source: str,
    *,
    source_name: str = "<memory>",
    source_sha256: str | None = None,
) -> dict[str, Any]:
    """Parse a script with ``ast``; never import, eval, or execute its contents."""
    tree = ast.parse(source, filename=source_name, type_comments=True)
    recipes: list[dict[str, Any]] = []
    top_level_names = {
        node.name: node for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }

    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        registration = None
        for decorator in node.decorator_list:
            if not isinstance(decorator, ast.Call) or _dotted_name(decorator.func).rsplit(".", 1)[-1] != "effect":
                continue
            if len(decorator.args) >= 1:
                registration = {
                    "name": _literal(decorator.args[0]),
                    "description": _literal(decorator.args[1]) if len(decorator.args) > 1 else None,
                    "line": int(decorator.lineno),
                }
                break
        if not registration or not isinstance(registration["name"], str):
            continue

        facts = _FunctionFacts(source, node)
        facts.visit(node)
        nested_helpers: list[dict[str, Any]] = []
        for helper in ast.walk(node):
            if not isinstance(helper, (ast.FunctionDef, ast.AsyncFunctionDef)) or helper is node:
                continue
            helper_facts = _FunctionFacts(source, helper)
            helper_facts.visit(helper)
            nested_helpers.append({
                "name": helper.name,
                "source_location": {"start_line": int(helper.lineno), "end_line": int(getattr(helper, "end_lineno", helper.lineno))},
                "observed_attributes": sorted(helper_facts.attributes),
                "recognized_semantics": sorted({sem for call in helper_facts.calls for sem in call["semantics"]}),
                "call_sites": sorted(helper_facts.calls, key=lambda c: (c["line"], c["column"])),
                "control_flow": sorted(helper_facts.control_flow, key=lambda item: item["line"]),
            })
        nested_helpers.sort(key=lambda helper: (helper["source_location"]["start_line"], helper["name"]))
        local_calls = sorted({
            call["name"] for call in facts.calls
            if call["name"] in top_level_names and call["name"] != node.name
        })
        direct_semantics = {sem for call in facts.calls for sem in call["semantics"]}
        semantics = set(direct_semantics)
        all_attributes = set(facts.attributes)
        for helper in nested_helpers:
            semantics.update(helper["recognized_semantics"])
            all_attributes.update(helper["observed_attributes"])
        has_time_inputs = any(
            attr in {"c.t", "c.lt", "e.d", "e.start", "e.end"}
            or attr.startswith(("e.o.",))
            for attr in all_attributes
        )
        if has_time_inputs:
            semantics.add("time_dependent_recipe")
        if has_time_inputs and "time_or_value_curve_helper" in semantics:
            semantics.add("procedural_animation_curve_candidate")
        if "subject_occlusion_mode" in semantics or any(attr in {"c.m", "c.fx", "c.fy", "c.fw"} for attr in all_attributes):
            semantics.add("subject_tracking_or_mask_dependency")

        recipes.append({
            "name": registration["name"],
            "description": registration["description"],
            "function": node.name,
            "source_location": {
                "decorator_line": registration["line"],
                "start_line": int(node.lineno),
                "end_line": int(getattr(node, "end_lineno", node.lineno)),
            },
            "direct_local_helpers": local_calls,
            "observed_attributes": sorted(all_attributes),
            "direct_semantics": sorted(direct_semantics),
            "recognized_semantics": sorted(semantics),
            "call_sites": sorted(facts.calls, key=lambda c: (c["line"], c["column"])),
            "control_flow": sorted(facts.control_flow, key=lambda item: item["line"]),
            "scene_ir_candidates": [
                {"source_line": call["line"], **call["candidate_primitive"]}
                for call in facts.calls if call["candidate_primitive"] is not None
            ],
            "nested_helpers": nested_helpers,
            "translation_status": "analysis_only",
            "translation_confidence": "not_assessed",
        })

    recipes.sort(key=lambda recipe: (recipe["source_location"]["start_line"], recipe["name"]))
    digest = source_sha256 or hashlib.sha256(source.encode("utf-8")).hexdigest()
    return {
        "schema": SCHEMA_VERSION,
        "analyzer": {"name": "Coffee Python Effect Analyzer", "version": ANALYZER_VERSION, "executes_source": False},
        "source": {"name": source_name, "sha256": digest, "line_count": len(source.splitlines())},
        "recipe_count": len(recipes),
        "recipes": recipes,
        "accuracy_note": "AST observations only. Recognized semantics are candidates, not proof of CapCut equivalence.",
    }


def analyze_file(path: Path) -> dict[str, Any]:
    path = Path(path)
    raw = path.read_bytes()
    source = raw.decode("utf-8-sig")
    return analyze_source(source, source_name=str(path), source_sha256=hashlib.sha256(raw).hexdigest())


def _print_summary(manifest: dict[str, Any], selected: str | None = None) -> None:
    recipes = manifest["recipes"]
    if selected:
        recipes = [recipe for recipe in recipes if recipe["name"].lower() == selected.lower()]
    if selected and not recipes:
        raise SystemExit(f"Unknown effect {selected!r}; list available effects without --effect.")
    print(f"{manifest['source']['name']}  |  {len(recipes)} recipe(s)  |  sha256 {manifest['source']['sha256'][:16]}")
    for recipe in recipes:
        loc = recipe["source_location"]
        semantics = ", ".join(recipe["recognized_semantics"]) or "no recognized operations"
        print(f"\n{recipe['name']} — {recipe['function']} (L{loc['start_line']}-L{loc['end_line']})")
        print(f"  {recipe['description'] or '(no description)'}")
        print(f"  Observed: {semantics}")
        if not selected:
            print(f"  Direct call sites: {len(recipe['call_sites'])} · nested helpers: {len(recipe['nested_helpers'])} · status: analysis only")
            continue
        for call in recipe["call_sites"]:
            tags = ", ".join(call["semantics"])
            print(f"    L{call['line']}:{call['column']} {call['expression']}" + (f" [{tags}]" if tags else ""))
        if recipe["control_flow"]:
            print("  Control flow:")
            for flow in recipe["control_flow"]:
                detail = flow.get("condition") or f"{flow.get('target')} in {flow.get('iterable')}"
                print(f"    L{flow['line']} {flow['kind']}: {detail}")
        if recipe["scene_ir_candidates"]:
            print("  Scene IR candidates (expressions preserved; not translated):")
            for candidate in recipe["scene_ir_candidates"]:
                print(f"    L{candidate['source_line']} {candidate['primitive']}: {candidate['parameters_as_source_expressions']}")
        for helper in recipe["nested_helpers"]:
            hloc = helper["source_location"]
            hsem = ", ".join(helper["recognized_semantics"]) or "no recognized operations"
            print(f"  Helper {helper['name']} (L{hloc['start_line']}-L{hloc['end_line']}): {hsem}")
            for call in helper["call_sites"]:
                tags = ", ".join(call["semantics"])
                print(f"    L{call['line']}:{call['column']} {call['name']}" + (f" [{tags}]" if tags else ""))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("script", nargs="?", type=Path, default=DEFAULT_SCRIPT, help="Python effect script to inspect")
    parser.add_argument("--effect", help="show one registered effect by name")
    parser.add_argument("--json-out", type=Path, help="write the full analysis manifest as JSON")
    args = parser.parse_args(argv)
    manifest = analyze_file(args.script)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    _print_summary(manifest, args.effect)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
