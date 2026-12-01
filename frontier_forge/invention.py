"""User-authored concepts and restricted, reviewed application schemas."""
from __future__ import annotations
from uuid import uuid4
from .models import Discovery
from .blueprint import validate_blueprint

SECTORS=frozenset(('AI','Robotics','Energy','Biotech','Accessibility','Web','Design','Security','Agriculture','Other'))


def create_idea(title: str, sector: str, problem: str) -> Discovery:
    if not isinstance(title,str) or not 5 <= len(title.strip()) <= 160:
        raise ValueError('Title must contain 5..160 characters')
    if not isinstance(problem,str) or not 8 <= len(problem.strip()) <= 600:
        raise ValueError('Problem must contain 8..600 characters')
    if sector not in SECTORS:
        raise ValueError('Unknown sector')
    return Discovery(uid=uuid4().hex[:20], title=title.strip(), source='user-idea',source_url='',published_at='',
                     summary=problem.strip(),sector=sector,metrics={'authorship':'user-originated',
                     'provenance':'idea supplied by owner; market and technical claims not corroborated'})


def save_custom_blueprint(store, uid: str, fields: list[dict]) -> dict:
    record=store.get(uid)
    if not record:
        raise ValueError('No such project')
    if record['status'] not in ('approved','built'):
        raise PermissionError('Approval required before setting project build schema')
    if not isinstance(fields,list):
        raise ValueError('Fields must be a list')
    validated=validate_blueprint({'source_record_id':uid, 'kind':'reviewed_custom_schema',
                                 'title':record['title'][:160], 'sector':record['sector'], 'status':'experimental',
                                 'fields':fields,'reviewed':True, 'execution':'reviewed HTML template, no generated code execution'})
    for f in validated['fields']:
        if type(f.get('required',True)) is not bool:
            raise ValueError('required must be boolean')
    with store.connection:
        store.connection.execute('''INSERT INTO project_specs(uid,blueprint) VALUES (?,?)
          ON CONFLICT(uid) DO UPDATE SET blueprint=excluded.blueprint''',(uid,__import__('json').dumps(validated)))
    return validated


def get_custom_blueprint(store, uid: str) -> dict | None:
    import json
    row=store.connection.execute('SELECT blueprint FROM project_specs WHERE uid=?',(uid,)).fetchone()
    return json.loads(row['blueprint']) if row else None
