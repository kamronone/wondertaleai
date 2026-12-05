"""Offline unit tests of audience and delivery predicates; no network or PostgreSQL."""
import sqlite3
import pytest
from telegram_accounts import SCHEMA as AUTH_SCHEMA,credential_tag,identity_key
from telegram_broadcasts import SCHEMA,TTL,audience_rows,delivery_payload,cancel_queued_deliveries

SECRET='test-only-secret'
NOW=100000

def sql(c,q,args=()):return c.execute(q,args)

@pytest.fixture
def db():
    c=sqlite3.connect(':memory:')
    c.execute('PRAGMA foreign_keys=ON')
    c.execute('CREATE TABLE parents(id TEXT PRIMARY KEY,password_hash TEXT)')
    c.execute('CREATE TABLE parent_email_status(owner_id TEXT PRIMARY KEY,verified_at TEXT)')
    for q in (*AUTH_SCHEMA,*SCHEMA):c.execute(q)
    for owner,chat,lang in [('admin',10,'en'),('a',11,'uz'),('b',12,'ru'),('c',13,'en')]:
        c.execute('INSERT INTO parents VALUES(?,?)',(owner,'hash'))
        c.execute('INSERT INTO parent_email_status VALUES(?,?)',(owner,'verified'))
        tag=credential_tag(SECRET,owner,'hash')
        c.execute('INSERT INTO telegram_parent_links VALUES(?,?,?)',(owner,identity_key(SECRET,chat),tag))
        if owner in ('a','b'):c.execute('INSERT INTO telegram_news_prefs VALUES(?,?,?,?,?)',(owner,chat,lang,'consent-'+owner,tag))
    for cid in ('first','second'):
        c.execute('INSERT INTO telegram_news_campaigns VALUES(?,?,?,?,?,0)',(cid,'admin','News','all',NOW))
        for owner in ('a','b'):
            c.execute('INSERT INTO telegram_news_deliveries VALUES(?,?,?,?)',(cid,owner,'consent-'+owner,'claimed' if cid=='first' else 'queued'))
    c.commit()
    yield c
    c.close()

def test_audience(db):
    assert audience_rows(db,sql,SECRET,'all')==[('a','consent-a'),('b','consent-b')]
    assert audience_rows(db,sql,SECRET,'uz')==[('a','consent-a')]
    assert audience_rows(db,sql,SECRET,'en')==[]

def test_delivery_language(db):
    for owner,chat,footer in [('a',11,'Obunani bekor'),('b',12,'Отписка:')]:
        payload=delivery_payload(db,sql,SECRET,('first',owner),NOW)
        assert payload['chat_id']==chat and footer in payload['text']
        assert payload['link_preview_options']=={'is_disabled':True}

@pytest.mark.parametrize('query',[
    "DELETE FROM telegram_news_prefs WHERE owner_id='a'",
    "UPDATE telegram_news_prefs SET consent_id='new' WHERE owner_id='a'",
    "UPDATE telegram_news_prefs SET chat_id=99 WHERE owner_id='a'",
    "UPDATE parents SET password_hash='changed' WHERE id='a'",
    "UPDATE parent_email_status SET verified_at=NULL WHERE owner_id='a'",
    "DELETE FROM telegram_parent_links WHERE owner_id='a'",
])
def test_changed_recipient_rejected(db,query):
    db.execute(query)
    assert delivery_payload(db,sql,SECRET,('first','a'),NOW) is None
    assert delivery_payload(db,sql,SECRET,('first','b'),NOW)['chat_id']==12
    assert all(row[0]!='a' for row in audience_rows(db,sql,SECRET,'all')) or 'consent_id' in query

def test_cancel_and_expiry(db):
    assert delivery_payload(db,sql,SECRET,('first','a'),NOW+TTL+1) is None
    assert delivery_payload(db,sql,SECRET,('second','a'),NOW) is None
    db.execute("UPDATE telegram_news_campaigns SET cancelled=1 WHERE id='first'")
    assert delivery_payload(db,sql,SECRET,('first','a'),NOW) is None

def test_cancel_only_queued_for_owner(db):
    assert cancel_queued_deliveries(db,sql,'a')==1
    assert cancel_queued_deliveries(db,sql,'a')==0
    assert db.execute("SELECT campaign_id,owner_id,state FROM telegram_news_deliveries ORDER BY campaign_id,owner_id").fetchall()==[('first','a','claimed'),('first','b','claimed'),('second','a','cancelled'),('second','b','queued')]
