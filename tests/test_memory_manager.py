from datetime import datetime, timedelta, timezone
import sqlite3
from unittest.mock import patch

import pytest

from pilot.memory.manager import MemoryManager
from pilot.memory.schemas import EntityReference, ExtractionResult, MemoryCandidate
from pilot.memory.store import MemoryStore

T = datetime(2026, 1, 1, tzinfo=timezone.utc)


@pytest.fixture
def env(tmp_path):
    s = MemoryStore(str(tmp_path)); s.start_session("u", "s", T); s.start_session("v", "s", T)
    return s, MemoryManager(s)


def candidate(mid, timestamp, text, *, account=None, subject="Acme", attribute="status", value="active", kind="business_fact", scope="durable", certainty="confirmed", event=None, effective=None):
    ref = account or EntityReference(status="new", account_id=None, name="Acme", stakeholder_id=None, reason="explicit")
    return MemoryCandidate(account=ref, memory_type=kind, subject=subject, attribute=attribute, value=value, source_message_id=mid, source_quote=text, recorded_at=timestamp, effective_at=effective, event_status=event, assertion_status=certainty, scope=scope)


def process(store, manager, text, ts, *, user="u", **kwargs):
    mid = store.add_message(user, "s", "user", text, ts)
    c = candidate(mid, ts, text, **kwargs)
    result = manager.process(user, mid, ExtractionResult(candidates=(c,), rejected=()))
    return mid, result[0]


def ref(manager, user="u", i=0, person=None):
    a = manager.identities(user)[i]
    return EntityReference(status="resolved", account_id=a.account_id, name=a.name, stakeholder_id=person, reason="known")


def bootstrap(env):
    s, m = env
    _, dec = process(s, m, "Acme is active.", T)
    assert dec.action == "INSERT"
    return ref(m)


def test_new_account_memory_and_restart(env, tmp_path):
    s, m = env; account = bootstrap(env)
    rows = m.as_of("u", account.account_id, T)
    assert rows[0]["value"] == "active" and rows[0]["sources"][0]["quote"] == "Acme is active."
    m = MemoryManager(MemoryStore(str(tmp_path)))
    assert m.identities("u")[0].name == "Acme"
    assert m.as_of("v", account.account_id, T) == ()


def test_duplicate_provenance_and_point_in_time(env):
    s, m = env; a = bootstrap(env)
    mid, d = process(s, m, "Acme is active.", T + timedelta(days=1), account=a)
    assert d.action == "DEDUPLICATE"
    assert len(m.as_of("u", a.account_id, T)[0]["sources"]) == 1
    assert len(m.as_of("u", a.account_id, T + timedelta(days=2))[0]["sources"]) == 2
    assert m.process("u", mid, ExtractionResult(candidates=(), rejected=())) == (d,)


def test_stakeholder_ownership_and_foreign_keys(env):
    s, m = env; a = bootstrap(env)
    process(s, m, "Acme's Dana is CFO.", T, account=a, subject="Dana", attribute="role", value="CFO", kind="stakeholder")
    person = m.identities("u")[0].stakeholders[0]
    assert person.name == "Dana"
    _, action = process(s, m, "Acme's Dana likes brief proposals.", T, account=ref(m, person=person.stakeholder_id), subject="Dana", attribute="format", value="brief", kind="stakeholder_preference")
    assert action.action in ("INSERT", "MERGE")
    s.start_session("u", "s2", T)
    other_id = s.add_message("u", "s2", "user", "Contoso is active.", T)
    other = candidate(other_id, T, "Contoso is active.", account=EntityReference(status="new", account_id=None, name="Contoso", stakeholder_id=None, reason="new"), subject="Contoso")
    m.process("u", other_id, ExtractionResult(candidates=(other,), rejected=()))
    contoso = next(a for a in m.identities("u") if a.name == "Contoso")
    bad = EntityReference(status="resolved", account_id=contoso.account_id, name="Contoso", stakeholder_id=person.stakeholder_id, reason="forged")
    _, decision = process(s, m, "Contoso's Dana likes lengthy proposals.", T, account=bad, subject="Dana", attribute="format", value="lengthy")
    assert decision.action == "IGNORE"
    with s._connection() as conn:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO stakeholders(user_id,account_id,stakeholder_id,name,name_key,source_message_id,quote) VALUES (?,?,?,?,?,?,?)", ("v", a.account_id, "bad", "bad", "bad", 1, "x"))


def test_explicit_correction_and_compatible_preferences(env):
    s, m = env; a = bootstrap(env)
    _, first = process(s, m, "Acme prefers one-page proposals.", T, account=a, attribute="format", value="one-page", kind="account_preference")
    later = T + timedelta(days=3)
    _, correction = process(s, m, "Acme now prefers three-page proposals.", later, account=a, attribute="format", value="three-page", kind="account_preference")
    assert correction.action == "SUPERSEDE"
    before = m.as_of("u", a.account_id, T)
    assert {x["value"] for x in before} == {"active", "one-page"}
    assert all(x["valid_to"] is None and x["changed_recorded_at"] is None for x in before)
    assert {x["value"] for x in m.as_of("u", a.account_id, later)} == {"active", "three-page"}
    _, compatible = process(s, m, "Acme wants financial impact included.", later, account=a, attribute="content", value="financial impact", kind="account_preference")
    assert compatible.action == "MERGE"
    assert {x["value"] for x in m.as_of("u", a.account_id, later)} == {"active", "three-page", "financial impact"}
    with s._connection() as conn:
        assert conn.execute("SELECT lifecycle FROM memories WHERE memory_id = ?", (first.memory_id,)).fetchone()[0] == "superseded"


def test_dispute_temporary_and_tentative(env):
    s, m = env; a = bootstrap(env)
    _, d = process(s, m, "Acme is inactive.", T + timedelta(days=1), account=a, value="inactive")
    assert d.action == "DISPUTE"
    assert m.as_of("u", a.account_id, T)[0]["lifecycle"] == "active"
    assert {x["lifecycle"] for x in m.as_of("u", a.account_id, T + timedelta(days=1))} == {"disputed"}
    _, temp = process(s, m, "Acme is temporarily pending.", T + timedelta(days=2), account=a, value="pending", scope="temporary")
    _, tentative = process(s, m, "Acme might be closed.", T + timedelta(days=2), account=a, value="closed", certainty="tentative")
    assert temp.action in ("INSERT", "MERGE") and tentative.action in ("INSERT", "MERGE")
    assert len(m.as_of("u", a.account_id, T + timedelta(days=3))) == 4


def test_planned_and_actual_events_appended(env):
    s, m = env; a = bootstrap(env)
    _, d1 = process(s, m, "Acme pilot planned for April 10.", T, account=a, subject="pilot", attribute="date", value="April 10", kind="event", event="planned")
    _, d2 = process(s, m, "Acme pilot actually started April 15.", T + timedelta(days=1), account=a, subject="pilot", attribute="date", value="April 15", kind="event", event="occurred")
    assert d1.action in ("INSERT", "MERGE") and d2.action == "INSERT"
    events = [x for x in m.as_of("u", a.account_id, T + timedelta(days=2)) if x["memory_type"] == "event"]
    assert {x["event_status"] for x in events} == {"planned", "occurred"}


def test_future_and_backdated_effective_with_no_future_knowledge(env):
    s, m = env; a = bootstrap(env)
    recorded = T + timedelta(days=2)
    future = T + timedelta(days=5)
    text = "Acme now is inactive at 2026-01-06T00:00:00Z."
    _, d = process(s, m, text, recorded, account=a, value="inactive", effective=future)
    assert d.action == "SUPERSEDE"
    assert m.as_of("u", a.account_id, recorded)[0]["value"] == "active"
    assert m.as_of("u", a.account_id, future)[0]["value"] == "inactive"
    assert m.as_of("u", a.account_id, T)[0]["value"] == "active"
    assert m.as_of("u", a.account_id, T - timedelta(seconds=1)) == ()


def test_reject_invalid_identities_and_unsupported_candidates(env):
    s, m = env; a = bootstrap(env)
    fake_account = EntityReference(status="resolved", account_id=a.account_id, name="Acme", stakeholder_id=None, reason="forged")
    _, bad = process(s, m, "Acme is active.", T, user="v", account=fake_account)
    assert bad.action == "IGNORE" and m.identities("v") == ()
    ambig = EntityReference(status="ambiguous", account_id=None, name=None, stakeholder_id=None, reason="unclear")
    _, bad = process(s, m, "Acme is active.", T, account=ambig)
    assert bad.action == "IGNORE"
    _, bad = process(s, m, "Acme is active.", T, account=a, value="fabricated")
    assert bad.action == "IGNORE"
    mid = s.add_message("v", "s", "user", "Acme is active.", T)
    with pytest.raises(ValueError): m.process("u", mid, ExtractionResult(candidates=(), rejected=()))


def test_idempotent_processing_and_atomic_rollback(env):
    s, m = env; a = bootstrap(env)
    mid = s.add_message("u", "s", "user", "Acme is ready.", T)
    c = candidate(mid, T, "Acme is ready.", account=a, value="ready")
    result = ExtractionResult(candidates=(c, c), rejected=())
    original = m._apply
    calls = 0
    def fail_second(*args):
        nonlocal calls
        calls += 1
        if calls == 2: raise RuntimeError("failure")
        return original(*args)
    with patch.object(m, "_apply", side_effect=fail_second), pytest.raises(RuntimeError): m.process("u", mid, result)
    assert s.get_message("u", mid).processing_status == "pending"
    assert [x["value"] for x in m.as_of("u", a.account_id, T)] == ["active"]
    first = m.process("u", mid, result)
    assert m.process("u", mid, result) == first
    assert len(m.as_of("u", a.account_id, T)) == 2


def test_source_evidence_for_alias_and_scope(env):
    s, m = env; a = bootstrap(env)
    mid = s.add_message("u", "s", "user", "Acme is also called ACo.", T)
    m.add_alias("u", a.account_id, "ACo", mid, "Acme is also called ACo.")
    assert m.identities("u")[0].aliases == ("ACo",)
    with pytest.raises(ValueError): m.add_alias("v", a.account_id, "ACo", mid, "Acme is also called ACo.")


def test_reject_unowned_contact_without_supplied_contact_id(env):
    s, m = env; a = bootstrap(env)
    process(s, m, "Acme's Dana is CFO.", T, account=a, subject="Dana", attribute="role", value="CFO", kind="stakeholder")
    mid = s.add_message("u", "s", "user", "Contoso is active.", T)
    contoso_new = EntityReference(status="new", account_id=None, name="Contoso", stakeholder_id=None, reason="new")
    m.process("u", mid, ExtractionResult(candidates=(candidate(mid, T, "Contoso is active.", account=contoso_new, subject="Contoso"),), rejected=()))
    other = next(x for x in m.identities("u") if x.name == "Contoso")
    other_ref = EntityReference(status="resolved", account_id=other.account_id, name="Contoso", stakeholder_id=None, reason="known")
    _, decision = process(s, m, "Contoso's Dana wants brief reports.", T, account=other_ref, subject="Dana", attribute="format", value="brief", kind="stakeholder_preference")
    assert decision.action == "IGNORE"
    assert all(x["subject"] != "Dana" for x in m.as_of("u", other.account_id, T))


def test_extractor_uses_persisted_identity_snapshots(env):
    s, m = env; a = bootstrap(env)
    mid = s.add_message("u", "s", "user", "Acme is active.", T)
    class FakeExtractor:
        def extract(self, user_id, message_id, accounts):
            assert user_id == "u" and accounts[0].account_id == a.account_id
            return ExtractionResult(candidates=(candidate(mid, T, "Acme is active.", account=a),), rejected=())
    assert m.extract_and_process("u", mid, FakeExtractor())[0].action == "DEDUPLICATE"


def test_ignored_candidate_does_not_create_account(env):
    s, m = env
    mid = s.add_message("u", "s", "user", "UnknownCo is active.", T)
    account = EntityReference(status="new", account_id=None, name="UnknownCo", stakeholder_id="nonexistent", reason="new")
    c = candidate(mid, T, "UnknownCo is active.", account=account, subject="UnknownCo")
    result = m.process("u", mid, ExtractionResult(candidates=(c,), rejected=()))
    assert result[0].action == "IGNORE"
    assert m.identities("u") == ()


def test_extract_failure_keeps_source_pending(env):
    s, m = env
    mid = s.add_message("u", "s", "user", "Acme is active.", T)
    class BrokenExtractor:
        def extract(self, user_id, message_id, accounts):
            raise RuntimeError("provider failed")
    with pytest.raises(RuntimeError):
        m.extract_and_process("u", mid, BrokenExtractor())
    assert s.get_message("u", mid).processing_status == "pending"
    assert m.identities("u") == ()


def test_value_cannot_match_only_as_part_of_a_word(env):
    s, m = env; a = bootstrap(env)
    _, result = process(s, m, "Acme is inactive.", T, account=a, value="active")
    assert result.action == "IGNORE"


def test_multiple_future_corrections_do_not_replace_current_value(env):
    s, m = env; a = bootstrap(env)
    first = T + timedelta(days=2)
    second = T + timedelta(days=4)
    text1 = 'Acme now is inactive at 2026-01-03T00:00:00+00:00.'
    text2 = 'Acme now is pending at 2026-01-05T00:00:00+00:00.'
    process(s, m, text1, T, account=a, value='inactive', effective=first)
    process(s, m, text2, T + timedelta(hours=1), account=a, value='pending', effective=second)
    before = m.as_of('u', a.account_id, T + timedelta(days=1))
    assert {x['value'] for x in before} == {'active'}
    midway = m.as_of('u', a.account_id, T + timedelta(days=3))
    assert {x['value'] for x in midway} == {'inactive'}
    after = m.as_of('u', a.account_id, T + timedelta(days=5))
    assert {x['value'] for x in after} == {'pending'}


@pytest.mark.xfail(strict=True, reason='Overlapping scheduled corrections need bitemporal reconstruction')
def test_corrections_with_out_of_order_effective_dates_are_not_certain(env):
    s, m = env; a = bootstrap(env)
    later = T + timedelta(days=4)
    earlier = T + timedelta(days=2)
    process(s, m, 'Acme now is inactive at 2026-01-05T00:00:00+00:00.', T, account=a, value='inactive', effective=later)
    process(s, m, 'Acme now is pending at 2026-01-03T00:00:00+00:00.', T + timedelta(hours=1), account=a, value='pending', effective=earlier)
    midway = m.as_of('u', a.account_id, T + timedelta(days=3))
    assert len([x for x in midway if x['lifecycle'] == 'active' and x['assertion_status'] == 'confirmed']) <= 1
