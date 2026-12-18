import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
from fastapi.testclient import TestClient
from app.rag.retriever import cosine_similarity
from main import app


def test_cosine_similarity_math():
    a = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    b = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    c = np.array([0.0, 1.0, 0.0], dtype=np.float32)
    assert round(cosine_similarity(a, b), 4) == 1.0
    assert round(cosine_similarity(a, c), 4) == 0.0


def test_progress_endpoint_empty_student():
    with TestClient(app) as client:
        s_res = client.post(
            "/api/students/session",
            json={"display_name": "Meera", "grade": 10, "reading_level": "standard"},
        )
        assert s_res.status_code == 200
        sid = s_res.json()["student_id"]

        p_res = client.get(f"/api/progress/{sid}")
        assert p_res.status_code == 200
        data = p_res.json()
        assert data["display_name"] == "Meera"
        assert data["average_quiz_score"] == 0.0
        assert data["weak_concepts"] == []
