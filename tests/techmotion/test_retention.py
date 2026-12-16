from pathlib import Path
import pytest
from backend import config,storage,retention


@pytest.fixture
def sandbox(tmp_path,monkeypatch):
    for key,value in {'ROOT':tmp_path,'STATE':tmp_path,'PROJECTS':tmp_path/'temp/productions','DATA':tmp_path/'data','EXPORTS':tmp_path/'exports'}.items():
        monkeypatch.setattr(config,key,value)
        if hasattr(storage,key):monkeypatch.setattr(storage,key,value)
    storage.init_db()
    return tmp_path


def production():
    pid=storage.identifier();base=storage.project_dir(pid)
    with storage.connect() as db:db.execute('INSERT INTO projects VALUES(?,?,?,?)',(pid,'Keep this video',storage.now(),'{}'))
    (base/'output').mkdir(parents=True)
    (base/'output/youtube_720.mp4').write_bytes(b'fixture video contents')
    storage.write_json(base/'output/quality_report.json',{'passed':True,'outputs':[{'file':'youtube_720.mp4','passed':True}]})
    storage.write_json(base/'output/image-credits.json',{'license':'CC0'})
    (base/'generated').mkdir();(base/'generated/intermediate.wav').write_bytes(b'temporary')
    return pid,base


def test_save_survives_cleanup_and_unsaved_media_and_metadata_do_not(sandbox):
    pid,base=production();other,unsaved=production()
    saved=retention.save(pid);folder=Path(saved['folder'])
    assert (folder/'youtube_720.mp4').read_bytes()==b'fixture video contents'
    assert (folder/'image-credits.json').is_file() and not (folder/'intermediate.wav').exists()
    storage.write_json(config.DATA/'session.json',{'token':'session'})
    retention.finish('session')
    assert not base.exists() and not unsaved.exists()
    assert (folder/'youtube_720.mp4').exists()
    with storage.connect() as db:
        assert db.execute('SELECT COUNT(*) FROM projects').fetchone()[0]==0
        assert db.execute('SELECT COUNT(*) FROM saved_exports').fetchone()[0]==1


def test_new_session_token_prevents_stale_watcher_deletion(sandbox):
    _,base=production()
    storage.write_json(config.DATA/'session.json',{'token':'new-owner'})
    retention.finish('previous-owner')
    assert base.exists()


def test_missing_or_invalid_export_cannot_leave_partial_saved_video(sandbox):
    pid,base=production()
    (base/'output/youtube_720.mp4').unlink()
    with pytest.raises(ValueError):retention.save(pid)
    assert not list(config.EXPORTS.iterdir())


def test_cleanup_rejects_escape_and_preserves_original_sources(sandbox):
    original=sandbox/'personal-projects/recording.wav';original.parent.mkdir();original.write_bytes(b'original recording')
    with pytest.raises(ValueError):retention.remove_tree(sandbox/'personal-projects',sandbox/'temp')
    retention.purge()
    assert original.read_bytes()==b'original recording'


def test_completed_save_recovers_after_db_commit_interruption(sandbox):
    pid,_=production();saved=retention.save(pid)
    with storage.connect() as db:db.execute('DELETE FROM saved_exports')
    partial=config.EXPORTS/('.saving-'+storage.identifier());partial.mkdir();(partial/'incomplete.mp4').write_bytes(b'partial')
    retention.purge()
    assert not partial.exists()
    with storage.connect() as db:assert db.execute('SELECT id FROM saved_exports').fetchone()[0]==saved['id']
