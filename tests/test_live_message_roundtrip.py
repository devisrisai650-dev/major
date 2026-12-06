from fastapi import FastAPI
from fastapi.testclient import TestClient
from services import auth_service as auth, direct_messages as dm
from services.auth_api import router as auth_router

def test_live_message_roundtrip(tmp_path,monkeypatch):
    monkeypatch.setattr(auth,"DB_PATH",tmp_path/"auth.sqlite")
    monkeypatch.setattr(dm,"DB_PATH",tmp_path/"messages.sqlite")
    monkeypatch.setattr(auth,"_bootstrap_admin",lambda:None)
    monkeypatch.setenv("FLOODAI_EMAIL_VERIFICATION_REQUIRED","false")
    monkeypatch.setenv("FLOODAI_COOKIE_SECURE","false")
    auth.init_db()
    app=FastAPI()
    app.include_router(auth_router)
    app.include_router(dm.router)
    with TestClient(app) as a, TestClient(app) as b, TestClient(app) as c:
        for client,email in ((a,"a@example.invalid"),(b,"b@example.invalid"),(c,"c@example.invalid")):
            credentials={"email":email,"password":"local-test-only-123"}
            assert client.post("/api/auth/register",json=credentials).status_code==201
            assert client.post("/api/auth/login",json=credentials).status_code==200
        sent=a.post("/api/messages",json={"recipient_email":"b@example.invalid","message":"Test message only"})
        assert sent.status_code==201
        mid=sent.json()["id"]
        assert sent.json()["delivery"]=="STORED"
        assert a.get("/api/messages").json()["messages"][0]["read"] is False
        assert c.get("/api/messages").json()["messages"]==[]
        received=b.get("/api/messages").json()["messages"][0]
        assert received["id"]==mid and received["message"]=="Test message only"
        assert received["direction"]=="received"
        assert a.get("/api/messages").json()["messages"][0]["read"] is True
        assert b.post("/api/messages",json={"recipient_email":"a@example.invalid","message":"Test reply"}).status_code==201
        assert a.get("/api/messages").json()["messages"][-1]["message"]=="Test reply"
    with TestClient(app) as anonymous:
        assert anonymous.get("/api/messages").status_code==401
