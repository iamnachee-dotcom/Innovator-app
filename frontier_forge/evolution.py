"""Reviewed, measured, DATA-ONLY skill promotion; never installs executable skills."""
from __future__ import annotations
import math
import json
import re
from .skills import registered_skills


def measure_skill(store,skill_id: str,version: str,baseline:float,candidate:float,*,samples:int,reviewed:bool=False) -> dict:
    if not reviewed:raise PermissionError('Human review required for skill measurement')
    if skill_id not in {x['id'] for x in registered_skills()}:
        raise ValueError('Unknown registered skill')
    if not isinstance(version,str) or not re.fullmatch(r'[0-9][A-Za-z0-9_.-]{0,25}',version):
        raise ValueError('Invalid skill version')
    if type(samples) is not int or not 3<=samples<=100000:
        raise ValueError('At least three measured samples required')
    if any(type(n) not in (int,float) or not math.isfinite(n) for n in (baseline,candidate)) or baseline<=0 or candidate<0:
        raise ValueError('Finite positive baseline required')
    improvement=(baseline-candidate)/baseline*100
    promoted=bool(improvement>=5)
    result={'skill_id':skill_id,'version':version,'baseline':baseline,'candidate':candidate,'samples':samples,
            'improvement_percent':round(improvement,3),'promoted':promoted,'executable_code':False,
            'reviewed':True,'measurement_status':'owner-reported, not independently replicated',
            'note':'Promotion records relative performance only; no downloaded code or generated scripts are installed.'}
    with store.connection:
        store.connection.execute('''INSERT INTO skill_measurements(skill_id,version,measurement) VALUES (?,?,?)
           ON CONFLICT(skill_id,version) DO UPDATE SET measurement=excluded.measurement''',
           (skill_id,version,json.dumps(result)))
    return result


def skill_report(store) -> dict:
    return {'kind':'declarative-only', 'evaluations':[json.loads(r['measurement']) for r in store.connection.execute(
        'SELECT measurement FROM skill_measurements ORDER BY skill_id,version')]}
