"""Isolated HTTP integration tests. Synthetic accounts, no real Telegram calls."""
import sqlite3,time,uuid
from contextlib import contextmanager
import pytest
from fastapi import FastAPI,HTTPException,Header
from fastapi.testclient import TestClient
from story_friend_quests import SCHEMA,build_story_quests_router
from story_friend_quest_catalog import CATALOG
from magic_kingdom import SCHEMA as KINGDOM,state
from telegram_accounts import SCHEMA as AUTH,credential_tag,identity_key
from quest_notifications import SCHEMA as NOTIFY,claim_one,delivery,build_notification_router

KEYS={key:[row[3] for row in value["rows"]] for key,value in CATALOG.items()}
SECRET='synthetic-local-secret'
BASE='/api/story-quests'

@pytest.fixture
def setup(tmp_path,monkeypatch):
    for key,value in {'APP_ENV':'development','ENABLE_STORY_QUESTS':'true','ENABLE_MAGIC_KINGDOM':'true','ENABLE_QUEST_NOTIFICATIONS':'true','TELEGRAM_BOT_USERNAME':'WonderTestBot'}.items():monkeypatch.setenv(key,value)
    @contextmanager
    def conn():
        db=sqlite3.connect(tmp_path/'fixture.sqlite')
        db.execute('PRAGMA foreign_keys=ON')
        try:
            with db:yield db
        finally:db.close()
    def sql(c,q,args=()):return c.execute(q,args)
    with conn() as c:
        c.execute('CREATE TABLE parents(id TEXT PRIMARY KEY,password_hash TEXT,email TEXT)')
        c.execute('CREATE TABLE parent_email_status(owner_id TEXT PRIMARY KEY,verified_at TEXT)')
        c.execute('CREATE TABLE sessions(id TEXT PRIMARY KEY,owner_id TEXT,revoked INT,expires_at INT)')
        for q in (*SCHEMA,*KINGDOM,*AUTH,*NOTIFY):c.execute(q)
        for name in ('owner','friend','other','blocked'):
            c.execute('INSERT INTO parents VALUES(?,?,?)',(name,'hash',name+'@example.invalid'))
            c.execute('INSERT INTO parent_email_status VALUES(?,?)',(name,'verified'))
            c.execute('INSERT INTO sessions VALUES(?,?,0,?)',(name,name,int(time.time())+3600))
        tag=credential_tag(SECRET,'owner','hash')
        c.execute('INSERT INTO telegram_parent_links VALUES(?,?,?)',('owner',identity_key(SECRET,42),tag))
        c.execute('INSERT INTO quest_notification_prefs VALUES(?,?,?,?,?)',('owner',42,'ru','consent',tag))
    # Dependency doubles deliberately test router wiring, not real bearer/PIN validation.
    def parent(authorization:str|None=Header(None)):
        if not authorization or authorization not in ['Bearer '+n for n in ('owner','friend','other','blocked')]:raise HTTPException(401)
        return authorization.split()[1]
    def content(authorization:str|None=Header(None)):
        owner=parent(authorization)
        if owner=='blocked':raise HTTPException(403)
        return owner
    def sid(a):return parent(a)
    app=FastAPI()
    app.include_router(build_story_quests_router(connection=conn,sql=sql,is_pg=False,current_parent=parent,session_id=sid,content_dependency=content))
    app.include_router(build_notification_router(connection=conn,sql=sql,is_pg=False,secret=SECRET,current_parent=parent,session_id=sid,password_matches=lambda a,b:False,reserve_login=lambda e:True))
    return TestClient(app),conn,sql

def headers(who):return {'Authorization':'Bearer '+who}
def create(client,catalog='three-pigs-v1'):
    r=client.post(BASE,json={'catalog_id':catalog,'confirm_share':True},headers=headers('owner'))
    assert r.status_code==201,r.text
    return r.json()['code']
def attempt(client,code,who='friend',payload=None):
    return client.post(f'{BASE}/{code}/attempts',headers=headers(who),json=payload or {'attempt_id':str(uuid.uuid4()),'answers':KEYS['three-pigs-v1'],'confirm_participation':True})

def test_replay_and_score(setup):
    client,conn,sql=setup;code=create(client)
    body={'attempt_id':str(uuid.uuid4()),'answers':KEYS['three-pigs-v1'],'confirm_participation':True}
    first=attempt(client,code,payload=body);assert first.status_code==200,first.text
    assert first.json()['score']==10 and first.json()['attempts_remaining']==4
    assert attempt(client,code,payload=body).json()==first.json()
    assert attempt(client,code,payload={**body,'share_answers':True}).status_code==409
    with conn() as c:
        assert state(c,sql,'friend')['balance']==10
        assert c.execute('SELECT count(*) FROM quest_notification_outbox').fetchone()[0]==1

def test_privacy_and_revoke(setup):
    client,conn,sql=setup;code=create(client)
    assert attempt(client,code).status_code==200
    assert client.get(f'{BASE}/{code}/results',headers=headers('friend')).status_code==404
    result=client.get(f'{BASE}/{code}/results',headers=headers('owner')).json()
    assert result['attempts']==[{'score':10,'total':10,'selected_options':None}]
    assert client.delete(f'{BASE}/{code}',headers=headers('other')).status_code==404
    assert client.delete(f'{BASE}/{code}',headers=headers('owner')).status_code==204
    assert client.get(f'{BASE}/{code}',headers=headers('friend')).status_code==404
    with conn() as c:assert c.execute('SELECT count(*) FROM quest_notification_outbox').fetchone()[0]==0

def test_guard_and_limit(setup):
    client,conn,sql=setup;code=create(client)
    assert client.get(f'{BASE}/{code}').status_code==401
    assert client.get(f'{BASE}/{code}',headers=headers('blocked')).status_code==403
    assert attempt(client,code,who='blocked').status_code==403
    for _ in range(5):assert attempt(client,code).status_code==200
    assert attempt(client,code).status_code==429
    with conn() as c:assert state(c,sql,'friend')['balance']==10

def test_notification_recheck(setup):
    client,conn,sql=setup;code=create(client);assert attempt(client,code).status_code==200
    with conn() as c:event=claim_one(c,sql,False,int(time.time()))
    with conn() as c:
        assert delivery(c,sql,SECRET,event,int(time.time()))['chat_id']==42
        c.execute("UPDATE quest_notification_prefs SET chat_id=43 WHERE owner_id='owner'")
        assert delivery(c,sql,SECRET,event,int(time.time())) is None
        c.execute("UPDATE quest_notification_prefs SET chat_id=42 WHERE owner_id='owner'")
    assert client.delete('/api/quest-notifications',headers=headers('owner')).json()=={'enabled':False}
    with conn() as c:
        assert delivery(c,sql,SECRET,event,int(time.time())) is None
        assert c.execute('SELECT count(*) FROM quest_notification_outbox').fetchone()[0]==0

def test_consent_answers(setup):
    client,conn,sql=setup;code=create(client,'red-hood-v1')
    body={'attempt_id':str(uuid.uuid4()),'answers':KEYS['red-hood-v1'],'confirm_participation':True,'share_answers':True}
    assert attempt(client,code,payload=body).json()['score']==10
    assert client.get(f'{BASE}/{code}/results',headers=headers('owner')).json()['attempts'][0]['selected_options']==body['answers']
