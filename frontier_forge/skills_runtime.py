"""Lazy instruction-only Agent Skills, original local content, zero network or execution.

The metadata scan opens only the first 2KB of each SKILL.md. Skill bodies are
read only after selection, with a tight context limit. External/unknown skills
are NEVER auto-installed or dynamically imported.
"""
from __future__ import annotations
import re
from pathlib import Path

ROOT = Path(__file__).parent / 'agent_skills'
VALID_NAME = re.compile(r'[a-z][a-z0-9-]{2,49}\Z')
TOKEN = re.compile(r'[a-zA-Z][a-zA-Z0-9-]{2,35}')


def _metadata(path: Path) -> dict:
    if path.is_symlink() or path.parent.is_symlink() or path.stat().st_size > 12_000:
        raise ValueError('Invalid skill file')
    with path.open(encoding='utf-8') as fp:
        front = fp.read(2048).split('---',2)
    if len(front)<3 or front[0].strip():
        raise ValueError('Missing skill metadata')
    meta = {}
    for line in front[1].splitlines():
        k, sep, v = line.partition(':')
        if sep and k in ('name','description','tags','license'):
            meta[k] = v.strip().strip('"\'')
    if not VALID_NAME.fullmatch(meta.get('name','')) or meta['name'] != path.parent.name:
        raise ValueError('Invalid skill name')
    if not meta.get('description') or len(meta['description'])>200:
        raise ValueError('Invalid skill description')
    return {'name': meta['name'], 'description': meta['description'],
            'tags': [w.strip() for w in meta.get('tags','').split(',') if w.strip()],
            'license': meta.get('license','UNKNOWN'), 'kind': 'instruction-only'}


def catalog() -> list[dict]:
    return [_metadata(p) for p in sorted(ROOT.glob('*/SKILL.md'))]


def route_skills(goal: str, *, focus_mode: bool=False, max_skills:int=3) -> list[str]:
    """Deterministic minimal routing; never infer health status from a user's task."""
    if not isinstance(goal,str) or not 1 <= max_skills <= 5:
        raise ValueError('Invalid skill routing request')
    words=set(w.lower() for w in TOKEN.findall(goal[:4000]))
    scored=[]
    for entry in catalog():
        name=entry['name']
        if name=='focus-friendly':
            continue
        triggers=set(entry['tags'])
        score=len(words & triggers)
        if score:
            scored.append((-score,name))
    selected=[name for _,name in sorted(scored)][:max_skills-(1 if focus_mode else 0)]
    if focus_mode:
        selected.insert(0,'focus-friendly')
    return selected


def compose_context(goal:str, *, focus_mode:bool=False, max_chars:int=1400, requested:list[str]|None=None) -> dict:
    if not 120 <= max_chars <= 6000:
        raise ValueError('Context size must be between 120 and 6000 characters')
    known={s['name'] for s in catalog()}
    names=route_skills(goal,focus_mode=focus_mode) if requested is None else requested
    if len(names)>5 or len(set(names))!=len(names) or any(n not in known for n in names):
        raise ValueError('Unknown or duplicated skill')
    selected=[]; fragments=[]; remaining=max_chars
    for name in names:
        path=ROOT/name/'SKILL.md'
        content=path.read_text(encoding='utf-8').split('---',2)[-1].strip()
        header=f'[{name}]\n'
        if len(header)+30>remaining:break
        # Include only complete instruction lines: never cut a safety rule mid-sentence.
        allot=min(len(content), max(0,remaining//max(1,len(names)-len(selected))-len(header)-2))
        lines=[]; used=0
        for line in content.splitlines():
            if used+len(line)+1>allot:break
            lines.append(line);used+=len(line)+1
        if not lines:
            continue
        fragment=header+'\n'.join(lines).rstrip()+'\n'
        selected.append(name);fragments.append(fragment)
        remaining-=len(fragment)
    text='\n'.join(fragments)
    return {'kind':'untrusted-instruction-data','selected':selected,'text':text[:max_chars],
            'estimated_tokens':(len(text)+3)//4, 'max_chars':max_chars}


def focus_plan(goal:str, *, focus_mode:bool=False) -> dict:
    goal=' '.join(str(goal).split())[:240] or 'the next task'
    steps=[
        {'title':'Define one verifiable result','done_when':'One acceptance criterion is written'},
        {'title':'Collect the minimum evidence','done_when':'Sources and uncertainties are recorded'},
        {'title':'Make the smallest change','done_when':'A working example is saved'},
        {'title':'Test the actual behavior','done_when':'A repeatable test passes or fails visibly'},
        {'title':'Record the checkpoint','done_when':'Next action and outstanding blockers are noted'},
    ]
    return {'mode':'focus-friendly' if focus_mode else 'standard','goal':goal,
            'next_action':f'Write one acceptance criterion for: {goal}',
            'steps':steps if focus_mode else steps[:3],
            'advice':'Optional work-organization aid, not medical guidance.'}
