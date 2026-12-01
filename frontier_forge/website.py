"""A reviewed, static pilot microsite; does not invent clients or transmit lead data."""
from __future__ import annotations
import json
from html import escape


def _safe_js(value: dict) -> str:
    return json.dumps(value, ensure_ascii=False).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')


def render_pilot_site(record: dict, plan: dict) -> str:
    title = str(record['title'])[:170]
    sector = str(record.get('sector', 'Technology'))[:60]
    summary = str(record.get('summary', ''))[:550]
    source = str(record.get('source_url', ''))[:500]
    if not source.startswith(('https://github.com/', 'https://arxiv.org/', 'https://news.ycombinator.com/', 'https://www.youtube.com/')):
        source = ''
    pilot = {'title': title, 'sector': sector, 'summary': summary,
             'status': 'experimental concept; not verified or commercially available',
             'source_url': source, 'next_step': 'Gather customer feedback and measure an acceptance test.'}
    source_anchor = f'<a href="{escape(source, quote=True)}" target="_blank" rel="noopener noreferrer">Source material</a>' if source else 'Source not independently verified'
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)} | Frontier Forge Pilot</title>
<style>
:root{{font-family:system-ui,-apple-system,Segoe UI,sans-serif;color-scheme:dark;color:#f0f3fa;background:#111525}}
*{{box-sizing:border-box}}body{{margin:0}}main{{max-width:960px;margin:auto;padding:clamp(22px,6vw,64px)}}
nav,footer{{display:flex;justify-content:space-between;gap:15px;flex-wrap:wrap}}nav{{margin-bottom:80px}}nav b{{letter-spacing:.08em}}
nav span,.muted{{color:#aab7d0}}.eyebrow{{color:#8bc7fb;font-size:.9rem;letter-spacing:.1em;text-transform:uppercase}}
h1{{font-size:clamp(2.2rem,6vw,4.5rem);line-height:1.07;letter-spacing:-.045em;max-width:820px;margin:20px 0}}
p{{font-size:1.18rem;line-height:1.7;color:#cbd4e8;max-width:740px}}.actions{{display:flex;flex-wrap:wrap;gap:12px;margin:30px 0}}
button{{font:inherit;padding:13px 20px;border:1px solid #6c83ae;border-radius:12px;background:#3a78d1;color:white;cursor:pointer}}
button:nth-child(2){{background:transparent}}button:focus-visible,a:focus-visible{{outline:3px solid #ffdd87;outline-offset:4px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:18px;margin-top:85px}}.panel{{padding:26px;border:1px solid #38445c;background:#1a2136;border-radius:20px}}
.panel h2{{font-size:1.17rem}}.panel p{{font-size:1rem}}a{{color:#a7d9ff}}footer{{padding-top:45px;margin-top:90px;border-top:1px solid #38445c;color:#aab7d0;font-size:.85rem}}
</style></head><body><main><nav><b>✦ FRONTIER FORGE</b><span>Concept validation · not a product announcement</span></nav>
<div class="eyebrow">{escape(sector)} · proposed pilot</div>
<h1>{escape(title)}</h1><p>{escape(summary)}</p>
<div class="actions"><button id="download-brief" type="button">Download concept brief</button>
<button id="copy-summary" type="button">Copy concept summary</button></div>
<p id="feedback" role="status" class="muted">This is an experimental concept. No personal information is transmitted.</p>
<div class="grid"><section class="panel"><h2>What we know</h2><p>A dated source record was collected and this pilot page was generated. The source description remains unverified.</p></section>
<section class="panel"><h2>What still needs testing</h2><p>Customer need, competing solutions, functionality, permissions and production feasibility.</p></section>
<section class="panel"><h2>How to participate</h2><p>Download the concept brief to discuss it with collaborators. This page does not send inquiries or save contact information.</p></section></div>
<footer><span>Local-first pilot concept · Not commercially validated</span>{source_anchor}</footer>
</main><script>
'use strict';const brief={_safe_js(pilot)};
document.getElementById('download-brief').addEventListener('click',()=>{{
const blob=new Blob([JSON.stringify(brief,null,2)],{{type:'application/json'}});
const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download='frontier-forge-pilot-brief.json';
document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1500);
document.getElementById('feedback').textContent='Concept brief downloaded locally; nothing was submitted.';}});
document.getElementById('copy-summary').addEventListener('click',async()=>{{
try{{await navigator.clipboard.writeText(brief.title+'\\n'+brief.summary);document.getElementById('feedback').textContent='Summary copied.';}}
catch(e){{document.getElementById('feedback').textContent='Clipboard unavailable; select and copy the page summary above.';}}}});
</script></body></html>'''
