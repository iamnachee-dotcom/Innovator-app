"""Generate a functional, sector-specific database mini-app from a reviewed schema."""
from __future__ import annotations
import json
from html import escape
from importlib.resources import files
from .blueprint import validate_blueprint


def render_domain_app(record: dict, blueprint: dict) -> str:
    validate_blueprint(blueprint)
    if blueprint.get("source_record_id") != record.get("uid"):
        raise ValueError("Blueprint does not match record")
    seed = {"uid": str(record["uid"]), "blueprint": blueprint}
    # JSON is data only; breakouts from script context are encoded.
    embedded = json.dumps(seed, ensure_ascii=True, separators=(",", ":")).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    template = files("frontier_forge").joinpath("templates/domain_app.html").read_text(encoding="utf-8")
    return template.replace("{{TITLE}}", escape(str(blueprint["title"]), quote=True)).replace("{{DATA}}", embedded)
