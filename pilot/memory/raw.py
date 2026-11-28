"""Conservative user-scoped FTS retrieval without creating account identities."""
from datetime import datetime
import re
from pilot.memory.entity_resolver import _contains
from pilot.memory.extractor import _in_question
from pilot.memory.retriever import Evidence, Ranking, RetrievalResult, Source
from pilot.memory.store import _timestamp

# These are grammatical/date terms, not account or scenario facts.
_IGNORE = frozenset(('what','when','where','who','why','how','which','tell','please','is','was','does','do','can','could','the','i','we','my','our','a','an','compare','draft','prepare','summarize','show','give','january','february','march','april','may','june','july','august','september','october','november','december','monday','tuesday','wednesday','thursday','friday','saturday','sunday'))
_NAME = re.compile(r'(?<!\w)[A-Z][A-Za-z0-9\'&-]*(?:\s+[A-Z][A-Za-z0-9\'&-]*)*(?!\w)')
_SENTENCE = re.compile(r'(?<=[.!?])\s+|\n+')


def explicit_names(text):
    names = []
    for match in _NAME.finditer(text):
        words = match.group().split()
        words = [word for word in words if word.casefold() not in _IGNORE]
        if words:
            name = ' '.join(words)
            if name.casefold() not in {x.casefold() for x in names}:
                names.append(name)
    return names


# A role followed by a proper name identifies a person, not another account.
# Strip only when at least one other explicit name remains; otherwise abstain.
_PERSON = re.compile(r"\b(?:contact|stakeholder|representative|manager|owner)\s+([A-Z][A-Za-z0-9'&-]*(?:\s+[A-Z][A-Za-z0-9'&-]*)*)")

def account_names(text):
    people = list(_PERSON.finditer(text))
    masked = text
    for match in reversed(people):
        start, end = match.span(1)
        masked = masked[:start] + (' ' * (end - start)) + masked[end:]
    remaining = explicit_names(masked)
    return remaining if people and remaining else explicit_names(text)


def passage_matches(text, name):
    names = account_names(text)
    # Reject compound passages that may contain an additional unregistered entity.
    if re.search(r"\b(?:and|versus|vs)\b|&", text, re.IGNORECASE):
        return False
    return len(names) == 1 and names[0].casefold() == name.casefold() and _contains(text, name)


def retrieve_raw(store, user_id, query, ts, current_message_id, names, aliases=()):
    if len(names) != 1:
        return None
    name = names[0]
    # A query must explicitly contain the exact name; never infer one from pronouns.
    if not _contains(query, name):
        return None
    terms = re.findall(r'[^\W_]+', name, flags=re.UNICODE)
    if not terms:
        return None
    variants = tuple(dict.fromkeys((name, *aliases)))
    phrase = ' OR '.join('"' + ' '.join(re.findall(r'[^\W_]+', variant, flags=re.UNICODE)) + '"' for variant in variants if re.findall(r'[^\W_]+', variant, flags=re.UNICODE))
    with store._connection() as db:
        # Ranking corpus contains only the requesting user's messages at business time.
        db.execute("CREATE VIRTUAL TABLE temp.raw_rank USING fts5(body, tokenize='porter unicode61')")
        db.execute("INSERT INTO raw_rank(rowid,body) SELECT message_id,content FROM messages WHERE user_id=? AND role='user' AND timestamp<=? AND message_id!=?", (user_id, _timestamp(ts), current_message_id))
        rows = db.execute("SELECT m.*,bm25(raw_rank) AS score FROM raw_rank JOIN messages m ON m.message_id=raw_rank.rowid WHERE raw_rank MATCH ? AND m.user_id=? ORDER BY score,m.timestamp DESC,m.message_id DESC", (phrase, user_id)).fetchall()
    evidence = []
    for row in rows:
        for passage in _SENTENCE.split(row['content']):
            passage = passage.strip()
            if not passage or not any(passage_matches(passage, variant) for variant in variants) or _in_question(passage, row['content']):
                continue
            stamp = datetime.fromisoformat(row['timestamp'])
            evidence.append(Evidence(evidence_id=str(row['message_id']), account_id='', text=passage,
                sources=(Source(message_id=row['message_id'], quote=passage, timestamp=stamp),), timestamp=stamp,
                valid_from=None, valid_to=None, assertion_status='unverified_user_statement', lifecycle='unknown',
                scope='unknown', applicability='historical_context_not_current', retrieval_method='fts_message',
                ranking=Ranking(lexical_match=True, preference_for_intent=False, stakeholder_match=False,
                                evidence_quality='unverified_user_statement', bm25=row['score']), role='user'))
    topic_terms = {term.casefold() for term in re.findall(r"[^\W_]+", query) if term.casefold() not in _IGNORE and all(term.casefold() not in variant.casefold().split() for variant in variants)}
    evidence.sort(key=lambda e: (-len(topic_terms.intersection(term.casefold() for term in re.findall(r"[^\W_]+", e.text))), e.ranking.bm25 or 0.0, -e.timestamp.timestamp(), -int(e.evidence_id)))
    return name, tuple(evidence[:30])
