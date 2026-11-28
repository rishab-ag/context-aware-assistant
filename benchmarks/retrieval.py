"""Deterministic local six-month synthetic benchmark; no model or network calls."""
import json
import math
from pathlib import Path
import statistics
import tempfile
import time
from datetime import datetime, timedelta, timezone

from pilot.memory.manager import MemoryManager
from pilot.memory.retriever import MemoryRetriever, RetrievalRequest
from pilot.memory.store import MemoryStore, _timestamp


def main():
    with tempfile.TemporaryDirectory(prefix='pilot-retrieval-benchmark-') as directory:
        store = MemoryStore(directory)
        MemoryManager(store)
        start = datetime(2026, 1, 1, tzinfo=timezone.utc)
        with store._connection() as conn:
            conn.execute("INSERT INTO users(user_id) VALUES (?)", ('synthetic',))
            for day in range(180):
                stamp = _timestamp(start + timedelta(days=day))
                conn.execute("INSERT INTO sessions(user_id,session_id,started_at) VALUES (?,?,?)", ('synthetic',f'day-{day:03}',stamp))
                for account in range(15):
                    aid = f'account-{account:02}'
                    name = f'Company{account:02}'
                    text = f'{name} pilot milestone update number {day}: status reviewed.'
                    cur = conn.execute("INSERT INTO messages(user_id,session_id,role,content,timestamp,processing_status) VALUES (?,?,?,?,?,?)", ('synthetic',f'day-{day:03}','user',text,stamp,'processed'))
                    mid = cur.lastrowid
                    if day == 0:
                        conn.execute("INSERT INTO accounts(user_id,account_id,name,name_key,source_message_id,quote) VALUES (?,?,?,?,?,?)", ('synthetic',aid,name,name.casefold(),mid,text))
                    mem = f'mem-{account:02}-{day:03}'
                    conn.execute("INSERT INTO memories(user_id,account_id,memory_id,stakeholder_id,subject,subject_key,memory_type,attribute,attribute_key,value,assertion_status,recorded_at,effective_at,valid_from,valid_to,lifecycle,changed_recorded_at,scope,event_status) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", ('synthetic',aid,mem,None,name,name.casefold(),'event','pilot milestone','pilot milestone','reviewed','confirmed',stamp,None,None,None,'active',None,'durable','occurred'))
                    conn.execute("INSERT INTO memory_sources(user_id,memory_id,message_id,quote) VALUES (?,?,?,?)", ('synthetic',mem,mid,text))
        retriever = MemoryRetriever(store)
        times=[]
        counts=[]
        for i in range(30):
            request=RetrievalRequest(user_id='synthetic',account_ids=(f'account-{i%15:02}',),entity_status='resolved',query='pilot milestone reviewed',as_of=start+timedelta(days=181),limit=30)
            before=time.perf_counter()
            result=retriever.retrieve(request)
            times.append((time.perf_counter()-before)*1000)
            counts.append(len(result.evidence))
            assert result.status=='ok'
        ordered=sorted(times)
        print(json.dumps({'accounts':15,'days':180,'sessions':180,'messages':2700,'memories':2700,'queries':len(times),'median_ms':round(statistics.median(times),3),'p95_ms':round(ordered[math.ceil(.95*len(ordered))-1],3),'db_bytes':Path(store.path).stat().st_size,'results_min':min(counts),'results_max':max(counts)},sort_keys=True))


if __name__=='__main__':
    main()
