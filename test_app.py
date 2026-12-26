import os
from unittest.mock import MagicMock

# app.py needs a URI at import time; no real database is contacted
os.environ.setdefault("MONGO_URI", "mongodb://localhost:27017/test_db")

import mongomock
import pytest
from bson.objectid import ObjectId

from app import app, mongo

STUDENT_ID = "66fddff25f4b5f6a0a123456"


@pytest.fixture
def client(monkeypatch):
    db = mongomock.MongoClient().test_db
    db.students.insert_one({"_id": ObjectId(STUDENT_ID), "name": "Test Student",
                            "email": "test@student.com", "course": "Flask"})
    monkeypatch.setattr(mongo, "db", db)
    monkeypatch.setattr(mongo, "cx", MagicMock())
    app.config["TESTING"] = True
    return app.test_client()


def test_health_ok(client):
    assert client.get("/health").status_code == 200


def test_health_database_down(client):
    mongo.cx.admin.command.side_effect = Exception("down")
    assert client.get("/health").status_code == 503


def test_home_page(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Test Student" in response.data


def test_add_student(client):
    data = {"name": "New User", "email": "new@user.com", "course": "Python"}
    response = client.post("/add", data=data, follow_redirects=True)
    assert b"New User" in response.data


def test_add_student_missing_field(client):
    assert client.post("/add", data={"name": "x"}).status_code == 400


def test_update_student(client):
    data = {"name": "Updated Name", "email": "u@s.com", "course": "Docker"}
    response = client.post(f"/update/{STUDENT_ID}", data=data, follow_redirects=True)
    assert b"Updated Name" in response.data


def test_update_unknown_student(client):
    assert client.get(f"/update/{ObjectId()}").status_code == 404


def test_delete_student(client):
    response = client.get(f"/delete/{STUDENT_ID}", follow_redirects=True)
    assert b"Test Student" not in response.data


def test_delete_invalid_id(client):
    assert client.get("/delete/abc").status_code == 404
