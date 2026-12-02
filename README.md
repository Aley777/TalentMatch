# TalentMatch · Akıllı CV ve İş Eşleştirme

CV'nizi yükleyin, ilanlarla eşleşme puanınızı görün ve **her puanın hangi yetkinlikten geldiğini** inceleyin.
Eksik yetkinlikleriniz belirlenir, kişiselleştirilmiş bir gelişim planı sunulur ve başvurularınızı takip edebilirsiniz.

Rastgele bir AI puanı yerine **açıklanabilir, deterministik bir algoritma** kullanılır. Aynı CV ve ilan her zaman aynı puanı üretir, puanın her parçası bir yetkinliğe atfedilir.

## Özellikler

- **CV analizi:** PDF, DOCX ve TXT yükleme. Bölüm tespiti (Deneyim, Eğitim, Yetenekler, Projeler), tarih aralıklarından deneyim yılı, yetkinlik başına kanıt cümlesi ve seviye (Başlangıç, Temel, Orta, İleri).
- **İlan ayrıştırma:** İlan metninden zorunlu/tercih edilen yetkinlikler ve minimum deneyim otomatik çıkarılır.
- **Açıklanabilir eşleşme:** Puanın yetkinlik bazında dökümü ve CV'den kanıt cümlesi.
- **Gelişim planı:** Bir yetkinliği kazanmanın ilanlardaki puana etkisi simüle edilerek öncelik sıralaması yapılır.
- **Başvuru takibi:** Durum ve not yönetimi.
- **Hesaplar:** Kayıt/giriş (JWT), kullanıcı verisi izolasyonu.
- **İsteğe bağlı AI katmanı:** `ANTHROPIC_API_KEY` verilirse gelişim planı için 30-60-90 günlük yorum üretilir. Puanlama bu katmana bağlı değildir.

## İlan kaynakları

Örnek ilanlar demo amaçlıdır ve gerçek değildir (`SEED_DEMO_JOBS=false` ile kapatılır). Gerçek ilanları siz eklersiniz: ilan bağlantısını (LinkedIn dahil) ve metnini yapıştırın, yetkinlikler otomatik çıkarılır ve kartlardaki düğme sizi ilana götürür. LinkedIn'in ilan verisi otomatik çekilmez, çünkü LinkedIn genel kullanıma açık bir ilan arama API'si sunmaz ve otomatik veri toplama kullanım şartlarına aykırıdır.

## Eşleşme algoritması

```
puan = 85 × (ağırlıklı yetkinlik kapsamı) + 15 × min(adayın yılı / istenen yıl, 1)
```

| Öğe | Kural |
|---|---|
| Ağırlık | Zorunlu yetkinlik 3, tercih edilen 1 |
| Tam eşleşme | Seviye katsayısı kadar kredi: Başlangıç 0.5, Temel 0.65, Orta 0.85, İleri 1.0 |
| Yakın beceri | Eksik yetkinlik için ilişkili beceriden kısmi kredi (ör. Vue → React %50), ilişkili becerinin kendi seviye katsayısıyla çarpılır |
| Seviye | Deneyim bölümünde geçme, tarih aralığından yıl, "öğreniyorum" gibi bağlam ifadeleri |

Taksonomi `backend/app/data/skills.json` dosyasındadır (52 yetkinlik, takma adlar, ilişkili beceriler). Yeni yetkinlik eklemek için bu dosyayı düzenlemeniz yeterlidir. Eşleştirme aksan duyarsızdır, bu yüzden Türkçe karakterleri kaybeden PDF'ler de okunur.

## Mimari

```
backend/            FastAPI + SQLAlchemy
  app/services/     skills, extractor, parser, jobparser, matcher, coach  (saf Python, testli)
  app/routers/      auth, resumes, jobs, matches, applications
  tests/            birim ve API testleri
frontend/           Derleme gerektirmeyen ES module SPA (FastAPI tarafından servis edilir)
Dockerfile · docker-compose.yml · render.yaml · .github/workflows/ci.yml
```

API dokümantasyonu çalışırken `/docs` adresindedir.

## Yerelde çalıştırma

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp ../.env.example .env        # SECRET_KEY değerini değiştirin
uvicorn app.main:app --reload
# http://localhost:8000
pytest -q
```

## Docker

```bash
cp .env.example .env
docker compose up --build      # uygulama + PostgreSQL, http://localhost:8000
```

## Canlıya alma

Uygulama tek bir konteynerdir ve `PORT` ortam değişkenini kullanır. Gerekli ortam değişkenleri: `SECRET_KEY` (uzun, rastgele) ve `DATABASE_URL`.

- **Render:** Repoyu bağlayın, `render.yaml` blueprint'i servisi ve veritabanını oluşturur.
- **Railway / Fly.io / herhangi bir Docker ortamı:** `Dockerfile` ile derleyin, bir PostgreSQL ekleyin, `SECRET_KEY` ve `DATABASE_URL` tanımlayın.
- SQLite yalnızca geliştirme içindir. Konteyner yeniden oluşturulunca veri kaybolur, üretimde PostgreSQL kullanın.
- Frontend aynı alan adından servis edildiği için CORS ayarı gerekmez. Ayrı bir alan adı kullanırsanız `CORS_ORIGINS` değerini tanımlayın.

## GitHub'a ekleme

```bash
git init && git add . && git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/<kullanici>/talentmatch.git
git push -u origin main
```

`.env` dosyası `.gitignore` içindedir, gizli anahtarlar repoya girmez.

## Bilinen sınırlar ve yol haritası

- Tablolar uygulama açılışında `create_all` ile oluşturulur. Şema değişikliği gerektiğinde Alembic migrasyonları eklenmelidir.
- Taranmış (görüntü) PDF'ler için OCR yoktur. Bu durumda kullanıcıdan metni yapıştırması istenir.
- Kimlik doğrulamada e-posta doğrulama, şifre sıfırlama ve hız sınırlama (rate limiting) yoktur. Herkese açık yayında eklenmelidir.
- Taksonomi yazılım ağırlıklıdır. Diğer sektörler için `skills.json` genişletilmelidir.
- Olası geliştirmeler: gömme (embedding) tabanlı yetkinlik tanıma, ilan URL'sinden içe aktarma, e-posta hatırlatmaları.

## Lisans

MIT
