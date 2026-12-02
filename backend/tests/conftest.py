import os
import tempfile

_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["SECRET_KEY"] = "test-secret"
os.environ["ANTHROPIC_API_KEY"] = ""

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


SAMPLE_CV = """Ayşe Demir
Yazılım Geliştirici

Deneyim
Senior Frontend Developer - Nova Yazılım  2021 - Günümüz
Vue.js ve JavaScript ile kurumsal arayüzler geliştirdim. HTML, CSS ve Tailwind ile responsive tasarımlar yaptım.
Git ve GitHub ile ekip çalışması yürüttüm, Scrum ekibinde çalıştım.
Web Developer - Delta Bilişim  2019 - 2021
Node.js (Express) ile REST API yazdım, MySQL veritabanı kullandım. Docker ile uygulamaları paketledim.

Yetenekler
Python, pandas, İngilizce (B2), TypeScript öğreniyorum

Eğitim
Bilgisayar Mühendisliği, 2015 - 2019
"""
