"""Persistent chat conversation helpers."""
from datetime import datetime
from uuid import uuid4
from database import create_conversation, list_conversations, get_messages, save_message, rename_conversation, delete_conversation, clear_conversations

def now(): return datetime.now().isoformat(timespec="seconds")
def new_conversation(title="New conversation"):
    cid = str(uuid4())
    create_conversation(title, cid, now())
    return cid
def conversations(search=""): return list_conversations(search)
def messages(cid): return get_messages(cid)
def append(cid, role, content): save_message(cid, role, content, now())
def rename(cid,title): rename_conversation(cid,title.strip() or "Untitled conversation")
def remove(cid): delete_conversation(cid)
def clear_all(): clear_conversations()

