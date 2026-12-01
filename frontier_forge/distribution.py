"""Draft-only creator distribution kit. Never authenticates or posts to social platforms."""
from __future__ import annotations
import re

LIMITS={'youtube':5000,'instagram':2200,'tiktok':2200,'linkedin':3000}


def make_distribution_kit(record: dict) -> dict:
    title=str(record['title'])[:120].strip()
    sector=str(record['sector'])[:45].strip()
    summary=' '.join(str(record.get('summary','')).split())[:420]
    src=str(record.get('source_url',''))
    if not src.startswith('https://'): src=''
    marker='FICTIONAL EXAMPLE — ' if record.get('is_demo') else 'Unverified concept — '
    caption=(f'{marker}{title}\n\n{summary}\n\n'
             'What specific workflow would this improve? What evidence or alternative tools should we check?\n\n'
             f'{"Source lead: " + src if src else "Origin: user-authored idea"}\n'
             'This is a research draft, not a tested product claim.')
    hashtags='#Innovation #OpenSource #Technology'
    kit={'kind':'creator_draft_kit','uid':record['uid'],'published':False,'api_connected':False,
         'requires_review':True,'claims_verified':False,'drafts':{}}
    for platform,max_len in LIMITS.items():
        if platform=='youtube':
            c=caption+'\n\nVideo outline: 1) Current problem 2) Technology lead 3) Prototype demo 4) Competing tools 5) Open questions.'
        elif platform=='instagram':
            c=caption+'\n'+hashtags
        elif platform=='tiktok':
            c='Research idea: '+caption+'\n'+hashtags
        else:
            c=caption+'\n\nRequest: independent technical and market feedback.'
        kit['drafts'][platform]={'status':'draft — not published','title':title[:100],
                                 'caption':c[:max_len],'max_chars':max_len,'review_required':True}
    return kit
