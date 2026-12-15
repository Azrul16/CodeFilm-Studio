import pytest
from backend.worker import run_production
from backend.process import Cancelled

def test_transient_browser_failure_has_one_recovery_attempt(monkeypatch):
    calls=[];events=[]
    def execute(jid):
        calls.append(jid)
        if len(calls)==1:raise RuntimeError('Browser target closed')
    monkeypatch.setattr('backend.worker.execute',execute);monkeypatch.setattr('backend.worker.db.event',lambda *a,**kw:events.append(a))
    run_production('job');assert len(calls)==2 and len(events)==1

def test_retries_are_bounded_and_cancellation_is_not_retried(monkeypatch):
    calls=[]
    def execute(jid):calls.append(jid);raise RuntimeError('Browser out of memory')
    monkeypatch.setattr('backend.worker.execute',execute);monkeypatch.setattr('backend.worker.db.event',lambda *a,**kw:None)
    with pytest.raises(RuntimeError):run_production('job')
    assert len(calls)==2
    calls.clear()
    def cancel(jid):calls.append(jid);raise Cancelled('Cancelled by user')
    monkeypatch.setattr('backend.worker.execute',cancel)
    with pytest.raises(Cancelled):run_production('job')
    assert len(calls)==1
