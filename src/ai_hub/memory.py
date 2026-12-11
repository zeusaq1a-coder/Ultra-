from __future__ import annotations

import json
import re
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = Path(__import__('os').getenv('AI_HUB_DATA_DIR', str(ROOT / '.local'))).expanduser()
DB_PATH = DATA_DIR / 'memory.sqlite3'
SKILLS_DIR = ROOT / 'skills'


def _db() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute('''CREATE TABLE IF NOT EXISTS tasks (
        task_id TEXT PRIMARY KEY, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
        title TEXT NOT NULL, category TEXT NOT NULL, status TEXT NOT NULL,
        strategy TEXT NOT NULL DEFAULT '', changes_json TEXT NOT NULL DEFAULT '[]',
        outcome TEXT NOT NULL DEFAULT '', rating INTEGER, tags_json TEXT NOT NULL DEFAULT '[]'
    )''')
    con.execute('''CREATE TABLE IF NOT EXISTS lessons (
        lesson_id TEXT PRIMARY KEY, created_at TEXT NOT NULL, category TEXT NOT NULL,
        lesson TEXT NOT NULL, evidence TEXT NOT NULL DEFAULT '', confidence REAL NOT NULL DEFAULT 0.6,
        tags_json TEXT NOT NULL DEFAULT '[]', source_task_id TEXT
    )''')
    con.commit()
    return con


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def _tags(value: list[str] | str | None) -> list[str]:
    if isinstance(value, str):
        value = re.split(r'[^a-zA-Z0-9_-]+', value)
    return sorted({re.sub(r'[^a-z0-9_-]', '', str(x).lower()) for x in (value or []) if str(x).strip()})


def start_task(title: str, category: str = 'general', strategy: str = '', tags: list[str] | None = None) -> dict[str, Any]:
    task_id, now = uuid.uuid4().hex[:12], _now()
    with _db() as con:
        con.execute('INSERT INTO tasks(task_id,created_at,updated_at,title,category,status,strategy,tags_json) VALUES(?,?,?,?,?,?,?,?)',
                    (task_id, now, now, title[:500], category[:80].lower(), 'in_progress', strategy[:4000], json.dumps(_tags(tags))))
    return {'task_id': task_id, 'status': 'in_progress'}


def finish_task(task_id: str, status: str, changes: list[str] | None = None, outcome: str = '', rating: int | None = None) -> dict[str, Any]:
    if status not in {'completed', 'failed', 'partial', 'cancelled'}:
        raise ValueError('status must be completed, failed, partial, or cancelled')
    if rating is not None and not 1 <= rating <= 5:
        raise ValueError('rating must be between 1 and 5')
    with _db() as con:
        cur = con.execute('UPDATE tasks SET updated_at=?,status=?,changes_json=?,outcome=?,rating=? WHERE task_id=?',
                          (_now(), status, json.dumps((changes or [])[:100]), outcome[:8000], rating, task_id))
        if cur.rowcount == 0:
            raise ValueError(f'Unknown task_id: {task_id}')
    return {'task_id': task_id, 'status': status}


def add_lesson(category: str, lesson: str, evidence: str = '', confidence: float = 0.7,
               tags: list[str] | None = None, source_task_id: str | None = None) -> dict[str, Any]:
    if not 0 <= confidence <= 1:
        raise ValueError('confidence must be between 0 and 1')
    lesson_id = uuid.uuid4().hex[:12]
    with _db() as con:
        con.execute('INSERT INTO lessons VALUES(?,?,?,?,?,?,?,?)',
                    (lesson_id, _now(), category[:80].lower(), lesson[:4000], evidence[:4000], confidence,
                     json.dumps(_tags(tags)), source_task_id))
    return {'lesson_id': lesson_id, 'saved': True}


def search_memory(query: str = '', category: str = '', limit: int = 10) -> dict[str, Any]:
    limit = max(1, min(int(limit), 50))
    terms = [x for x in re.findall(r'[a-z0-9_-]+', query.lower()) if len(x) > 2]
    with _db() as con:
        tasks = [dict(r) for r in con.execute('SELECT * FROM tasks ORDER BY updated_at DESC LIMIT 200')]
        lessons = [dict(r) for r in con.execute('SELECT * FROM lessons ORDER BY created_at DESC LIMIT 300')]
    def score(row: dict[str, Any]) -> int:
        hay = ' '.join(str(row.get(k, '')) for k in ('title','category','strategy','outcome','lesson','evidence','tags_json')).lower()
        return sum(term in hay for term in terms)
    if category:
        tasks = [r for r in tasks if r['category'] == category.lower()]
        lessons = [r for r in lessons if r['category'] == category.lower()]
    if terms:
        tasks = sorted((r for r in tasks if score(r)), key=score, reverse=True)
        lessons = sorted((r for r in lessons if score(r)), key=score, reverse=True)
    for r in tasks:
        r['changes'] = json.loads(r.pop('changes_json'))
        r['tags'] = json.loads(r.pop('tags_json'))
    for r in lessons:
        r['tags'] = json.loads(r.pop('tags_json'))
    return {'tasks': tasks[:limit], 'lessons': lessons[:limit], 'database': str(DB_PATH)}


def recommend_strategy(task: str, category: str = 'general', tags: list[str] | None = None) -> dict[str, Any]:
    wanted = set(_tags(tags))
    wanted.update(_tags(category))
    wanted.update(_tags(task))
    history = search_memory(task, limit=20)
    relevant = []
    for lesson in history['lessons']:
        overlap = len(wanted.intersection(lesson['tags']))
        if lesson['category'] == category.lower() or overlap:
            relevant.append({**lesson, 'match_score': overlap + (2 if lesson['category'] == category.lower() else 0)})
    relevant.sort(key=lambda x: (x['match_score'], x['confidence']), reverse=True)
    skill_matches = list_skills(query=f'{category} {task}', limit=8)['skills']
    return {'task': task, 'suggested_skills': skill_matches, 'relevant_lessons': relevant[:8],
            'prior_tasks': history['tasks'][:5],
            'note': 'Recommendations are based on saved local history and skill descriptions; validate before applying.'}


def list_skills(query: str = '', limit: int = 30) -> dict[str, Any]:
    terms = set(_tags(query))
    skills = []
    if SKILLS_DIR.exists():
        for path in sorted(SKILLS_DIR.glob('*/SKILL.md')):
            body = path.read_text(encoding='utf-8')
            first = body.splitlines()[0] if body.splitlines() else path.parent.name
            desc = next((line[5:].strip() for line in body.splitlines() if line.lower().startswith('desc:')), '')
            tags = set(_tags(path.parent.name + ' ' + desc + ' ' + body[:800]))
            score = len(terms & tags)
            if not terms or score:
                skills.append({'skill_id': path.parent.name, 'title': first.lstrip('# ').strip(), 'description': desc,
                               'path': str(path.relative_to(ROOT)), 'match_score': score})
    skills.sort(key=lambda x: x['match_score'], reverse=True)
    return {'skills': skills[:max(1, min(limit, 50))]}


def get_skill(skill_id: str) -> dict[str, Any]:
    if not re.fullmatch(r'[a-z0-9_-]{1,80}', skill_id):
        raise ValueError('Invalid skill_id')
    path = SKILLS_DIR / skill_id / 'SKILL.md'
    if not path.is_file():
        raise ValueError(f'Skill not found: {skill_id}')
    return {'skill_id': skill_id, 'content': path.read_text(encoding='utf-8')}
