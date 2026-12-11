from ai_hub import memory


def test_task_lifecycle_and_lesson_search(tmp_path, monkeypatch):
    monkeypatch.setattr(memory, 'DATA_DIR', tmp_path)
    monkeypatch.setattr(memory, 'DB_PATH', tmp_path / 'memory.sqlite3')
    started = memory.start_task('Validate meta-analysis extraction', 'systematic-review',
                                strategy='Verify study-level rows against full text',
                                tags=['meta-analysis', 'data-extraction'])
    finished = memory.finish_task(started['task_id'], 'completed',
                                  changes=['Corrected duplicate DOI', 'Reconciled author-year'],
                                  outcome='All included studies checked', rating=5)
    lesson = memory.add_lesson('systematic-review',
                                'Always compare DOI, title, author and year before merging records.',
                                evidence='Duplicate audit caught a repeated cohort.',
                                tags=['deduplication', 'meta-analysis'], source_task_id=started['task_id'])
    found = memory.search_memory('duplicate DOI meta-analysis', limit=10)
    assert finished['status'] == 'completed'
    assert lesson['saved'] is True
    assert found['tasks'][0]['changes'][0] == 'Corrected duplicate DOI'
    assert found['lessons'][0]['lesson'].startswith('Always compare DOI')


def test_skill_catalog_and_strategy():
    catalog = memory.list_skills('systematic review meta analysis')
    assert any(item['skill_id'] == 'systematic-review' for item in catalog['skills'])
    skill = memory.get_skill('quality-assurance')
    assert 'NOT TESTED' in skill['content']
    strategy = memory.recommend_strategy('systematic review duplicate extraction', category='systematic-review')
    assert strategy['suggested_skills']
