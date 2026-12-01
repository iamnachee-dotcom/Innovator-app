"""Reviewable, escaped HTML controls for the local product studio."""
from __future__ import annotations
from html import escape
from .invention import SECTORS
from .skills import registered_skills


def create_panel(token: str) -> str:
    csrf=escape(token,quote=True)
    sectors=''.join(f'<option value="{escape(s,quote=True)}">{escape(s)}</option>' for s in sorted(SECTORS))
    skills=''.join(f'<option value="{escape(x["id"],quote=True)}">{escape(x["id"])}</option>' for x in registered_skills())
    return f'''<section class="card" id="create-idea"><h2>Start a new invention</h2>
<p>Describe a real problem, then approve a private product concept. The system will not invent an external citation.</p>
<form method="post" action="/action/new"><input type="hidden" name="uid" value="00000000000000000000"><input type="hidden" name="token" value="{csrf}">
<div class="fields"><input aria-label="Idea title" type="text" name="title" required minlength="5" maxlength="160" placeholder="Product or idea name">
<select aria-label="Industry" name="sector">{sectors}</select></div>
<label for="problem">Problem to solve</label><textarea id="problem" name="problem" required minlength="8" maxlength="600" placeholder="Who needs this? What should improve and how will you measure it?"></textarea>
<button class="primary" type="submit">Create private research project</button></form></section>
<details class="card" id="skill-trial"><summary>Measured skill evolution</summary><p>Record three or more benchmark samples for an existing, declarative skill. No generated code is executed or installed.</p>
<form method="post" action="/action/skill-trial"><input type="hidden" name="uid" value="00000000000000000000"><input type="hidden" name="token" value="{csrf}">
<div class="fields"><select aria-label="Skill" name="skill_id">{skills}</select>
<input aria-label="Revision" type="text" name="version" value="0.2" required maxlength="25">
<input aria-label="Baseline time" type="number" name="baseline" min="0.00001" step="any" required placeholder="Baseline">
<input aria-label="Candidate time" type="number" name="candidate" min="0" step="any" required placeholder="Candidate">
<input aria-label="Sample count" type="number" name="samples" min="3" max="100000" value="3" required></div>
<label><input type="checkbox" name="reviewed" required> I reviewed these measurements and understand they are self-reported</label>
<button type="submit">Record evaluated skill</button></form></details>'''


def record_tools(record: dict,token: str, evidence_count: int,trial_count: int) -> str:
    if record['status'] not in ('approved','built'):
        return ''
    csrf=escape(token,quote=True);uid=escape(record['uid'],quote=True)
    hidden=f'<input type="hidden" name="uid" value="{uid}"><input type="hidden" name="token" value="{csrf}">'
    return f'''<details class="studio-tools"><summary>Inspect evidence & configure app · {evidence_count} sources · {trial_count} trials</summary>
<p class="muted">Source notes and measurements are owner-entered, not independently verified. Rebuild to update exported reports.</p>
<form method="post" action="/action/evidence">{hidden}<fieldset><legend>Add public source annotation</legend>
<div class="fields"><input aria-label="Evidence URL" type="url" name="url" placeholder="https://github.com/..." maxlength="800" required>
<select aria-label="Kind of evidence" name="kind"><option>documentation</option><option>primary</option><option>secondary</option><option>alternative</option><option>counterevidence</option><option>interview</option></select></div>
<input aria-label="Source note" type="text" name="note" required maxlength="1200" placeholder="What this source might demonstrate (unverified)" style="width:100%">
<button type="submit">Save evidence note</button></fieldset></form>
<form method="post" action="/action/trial">{hidden}<fieldset><legend>Compare a real task to its baseline</legend>
<div class="fields"><input aria-label="Metric" type="text" name="metric" maxlength="60" required placeholder="Metric">
<input aria-label="Baseline value" type="number" name="baseline" min="0.00001" step="any" required placeholder="Before">
<input aria-label="Candidate value" type="number" name="candidate" min="0" step="any" required placeholder="After">
<input aria-label="Unit" type="text" name="unit" maxlength="30" required placeholder="seconds, errors, etc.">
<select aria-label="Improvement direction" name="direction"><option value="lower">Lower is better</option><option value="higher">Higher is better</option></select></div>
<button type="submit">Record self-reported measurement</button></fieldset></form>
<form method="post" action="/action/schema">{hidden}<fieldset><legend>Custom app data fields</legend>
<p class="muted">Provide 2–8 fields with validated types: text, textarea, number, date. Example: [{{"key":"task","label":"Task","type":"text"}},{{"key":"minutes","label":"Minutes","type":"number"}}]</p>
<textarea aria-label="Custom fields JSON" name="fields" maxlength="8000" placeholder="JSON array of 2–8 fields" required></textarea>
<button type="submit">Save reviewed app schema</button></fieldset></form></details>'''
