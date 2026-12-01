"""Safe, transparent artifacts; not a claim to have built the proposed business product."""
from __future__ import annotations
from html import escape
from pathlib import Path
from urllib.parse import urlparse
import json
import re
from .agents import ArchitectAgent, ReviewAgent
from .skills import propose_skill


def valid_link(url: str) -> str:
    parsed = urlparse(url)
    return url if parsed.scheme in ("https", "http") and parsed.netloc else "#"


def build_starter(record: dict, directory: str, *, ai_notes: str | None = None) -> Path:
    ReviewAgent().assert_approved(record)
    uid = record["uid"]
    if not re.fullmatch(r"[a-f0-9]{20}", uid):
        raise ValueError("Invalid record identifier")
    output = Path(directory).resolve() / f"experiment-{uid}"
    output.mkdir(parents=True, exist_ok=True)
    architecture = ArchitectAgent().run(_as_assessment(record))
    brief = "\n".join([
        f"# Opportunity validation brief: {record['title']}", "",
        "> Research hypothesis — not a validated market opportunity or deployable product.",
        "", f"**Sector:** {record['sector']}", f"**Source:** {record['source_url']}",
        f"**Source type:** {record['source']}", f"**Demonstration data:** {'YES — fictional example' if record['is_demo'] else 'No'}",
        f"**Triage score:** {record['score']}/100 (not a financial forecast)", "",
        "## Problem hypothesis", "", record["hypothesis"], "",
        "## Source excerpt (unverified assertions)", "", record["summary"], "",
        "## Test architecture", "", *[f"- {c}" for c in architecture["components"]], "",
        "## Acceptance criteria", "", *[f"- {item}" for item in architecture["acceptance_criteria"]], "",
        "## Validation questions", "", *[f"- {q}" for q in architecture["questions"]], "",
        "## Evidence caveats", "", *[f"- {q}" for q in record["risks"]], "",
        "## Falsification threshold", "",
        "Before building a business product, interview at least 5 intended users, review 3 competitors, "
        "and define one measurable success criterion. These are proposed checks, not completed research.", "",
    ])
    (output / "BRIEF.md").write_text(brief, encoding="utf-8")
    (output / "architecture.json").write_text(json.dumps(architecture, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (output / "source_record.json").write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (output / "SKILL_PROPOSAL.json").write_text(json.dumps(propose_skill(record), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if ai_notes:
        (output / "AI_NOTES.md").write_text("# Unverified Gemini analysis — review before relying on it\n\n" + ai_notes + "\n", encoding="utf-8")
    # Preserve the functional V2 app if a user invokes the older `build` command afterward.
    page = output / "index.html"
    notebook = output / "validation_notebook.html" if page.exists() and 'id="forge-seed"' in page.read_text(encoding="utf-8") else page
    notebook.write_text(_experiment_page(record, architecture), encoding="utf-8")
    notebook_readme = output / ("V1_NOTEBOOK_README.md" if notebook.name == "validation_notebook.html" else "README.md")
    notebook_readme.write_text(
        "# Opportunity experiment (not a finished application)\n\n"
        "Open `index.html` in any modern browser. The checklist and notes save **only in this browser** "
        "via localStorage. No personal data is sent anywhere. No API keys or external assets are used. "
        "Read `BRIEF.md` and verify licensing, competitors and customer demand before development.\n", encoding="utf-8")
    return output


def _as_assessment(record: dict):
    from .models import Assessment, Discovery
    d = Discovery(uid=record["uid"], title=record["title"], source=record["source"],
                  source_url=record["source_url"], published_at=record["published_at"],
                  summary=record["summary"], sector=record["sector"], is_demo=record["is_demo"],
                  metrics=record["metrics"])
    return Assessment(discovery=d, score=record["score"], feasibility=record["feasibility"],
                      evidence_strength=record["evidence_strength"], rationale=tuple(record["rationale"]),
                      risks=tuple(record["risks"]), hypothesis=record["hypothesis"],
                      target_user=record["target_user"], status=record["status"])


def _experiment_page(record: dict, architecture: dict) -> str:
    h = lambda value: escape(str(value), quote=True)
    items = "\n".join(
        f'<label class="check"><input type="checkbox" data-check="{i}"> <span>{h(q)}</span></label>'
        for i, q in enumerate(architecture["questions"]))
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{h(record['title'])} — Validation Experiment</title>
<style>
:root{{color-scheme:dark;font-family:Inter,ui-sans-serif,system-ui,Arial,sans-serif}}*{{box-sizing:border-box}}
body{{margin:0;background:#0b1020;color:#ecf4ff}}main{{max-width:860px;margin:0 auto;padding:50px 22px}}
.eyebrow{{color:#75decb;text-transform:uppercase;letter-spacing:.16em;font-size:12px;font-weight:700}}
h1{{font-size:clamp(28px,5vw,48px);line-height:1.1;max-width:750px}}p{{line-height:1.7;color:#bacad9}}
.panel{{background:#141e32;border:1px solid #344158;border-radius:16px;padding:24px;margin:22px 0}}h2{{margin-top:0}}
.check{{display:flex;align-items:start;gap:12px;padding:12px 0;border-top:1px solid #344158;line-height:1.5}}
input{{accent-color:#51d8bb;transform:scale(1.18);margin-top:4px}}textarea{{width:100%;min-height:170px;padding:16px;border:1px solid #40506c;border-radius:10px;background:#0c172a;color:white;font:inherit}}
a{{color:#7dd3fc;overflow-wrap:anywhere}}.tag{{display:inline-block;padding:7px 12px;background:#24354b;border-radius:100px;color:#b4ecdf;font-size:13px}}
footer{{color:#8192a6;font-size:13px;margin-top:34px}}
</style></head><body><main>
<div class="eyebrow">Frontier Forge · Human-approved experiment</div>
<h1>{h(record['title'])}</h1><span class="tag">{h(record['sector'])}</span>
<p>This page is a <strong>validation notebook</strong>, not an implemented product or evidence of customer demand.</p>
<section class="panel"><h2>Hypothesis to challenge</h2><p>{h(record['hypothesis'])}</p>
<p><strong>Starting source:</strong> <a href="{h(valid_link(record['source_url']))}" target="_blank" rel="noopener noreferrer">Inspect underlying discovery</a></p>
<p>{'DEMO / FICTIONAL INPUT — do not treat as a real discovery.' if record['is_demo'] else 'Live feed record — its technical claims remain unverified.'}</p></section>
<section class="panel"><h2>Validation checklist</h2>{items}</section>
<section class="panel"><h2>Research notes</h2><p>Saved locally in this browser only. Export or copy them if needed.</p>
<textarea id="notes" aria-label="Your research notes" placeholder="Find competing tools, speak with users, define an experiment..."></textarea>
<p id="save-status" role="status">No external data collection.</p></section>
<footer>Independent evidence and source licenses must be verified before any commercial release.</footer>
</main><script>
(function(){{'use strict';
const key='forge-experiment-{record['uid']}';
let saved={{}};
try{{saved=JSON.parse(localStorage.getItem(key)||'{{}}');}}catch(_e){{saved={{}};}}
const notes=document.getElementById('notes');notes.value=String(saved.notes||'');
const checks=Array.from(document.querySelectorAll('[data-check]'));
checks.forEach(function(c){{c.checked=!!(saved.checks||{{}})[c.dataset.check];}});
function save(){{const values={{}};checks.forEach(function(c){{values[c.dataset.check]=c.checked;}});
try{{localStorage.setItem(key,JSON.stringify({{notes:notes.value,checks:values}}));document.getElementById('save-status').textContent='Saved in this browser.';}}
catch(_e){{document.getElementById('save-status').textContent='Local storage unavailable; copy your notes manually.';}}}}
notes.addEventListener('input',save);checks.forEach(function(c){{c.addEventListener('change',save);}});
}})();
</script></body></html>'''
