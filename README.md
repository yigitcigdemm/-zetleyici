# AI Destekli Metin Özetleme Web Uygulaması (Vibe Coding)

**Ders:** WEB PROGRAMLAMA DERSİ – UYGULAMA ÖDEVİ (Güz-2026) / YBS 457 Web Uygulama Geliştirme  
**Öğretim Üyesi:** Doç. Dr. Zühre AYDIN  
**Konu:** Yapay Zekâ Destekli (Vibe Coding) Metin Özetleme Web Sitesi Tasarımı  

---

## 1. Problem Tanımı
Kullanıcıların karşılaştıkları uzun duyuru, haber, kurumsal metin veya makale gibi içerikleri hızlıca anlayabilmeleri için bu metinlerin yapılandırılmış, öz ve kısa bir biçimde özetlenmesine ihtiyaç duyulmaktadır. 

Bu projenin amacı; kullanıcıdan alınan 10 ile 2.000 karakter aralığındaki bir Türkçe metni işleyen, büyük dil modeli (LLM) servisine güvenli kurallar ve istem (prompt) dahilinde ileten ve sonucu **tam üç kısa maddeden oluşan bir JSON formatında** doğrulanmış olarak kullanıcı arayüzünde sunan modüler, güvenli ve test edilmiş bir Django web uygulaması geliştirmektir.

---

## 2. Kabul Ölçütleri (Acceptance Criteria)
Uygulamanın başarılı kabul edilmesi için aşağıdaki teknik ve iş kuralları sağlanmalıdır:
1. **Girdi Doğrulaması:** 10 ile 2.000 karakter arasındaki metinler kabul edilir.
2. **Boş Giriş Reddi:** Boş bırakılan veya yalnızca boşluk karakterlerinden (`whitespace`) oluşan girişler hem istemci hem sunucu tarafında reddedilir ve kullanıcıya açıklayıcı hata gösterilir (HTTP 400).
3. **Karakter Sınırı Dışı Girişler:** 10 karakterden kısa veya 2.000 karakterden uzun metinler reddedilir (HTTP 400).
4. **Çıktı Bütünlüğü:** Başarılı işlem sonucunda ekranda **tam 3 kısa metin maddesi** listelenir (HTTP 200).
5. **Dış Servis / Doğrulama Güvenliği:** Model geçersiz bir JSON döndürdüğünde, madde sayısı 3 olmadığında veya dış API zaman aşımına uğradığında sunucu çökmeyip kontrollü hata döndürür (HTTP 502).
6. **XSS Güvenliği:** Modelden dönen metinler sayfaya `innerHTML` yerine `textContent` ve `replaceChildren` kullanılarak güvenle yazdırılır.

---

## 3. Sözde Kod (Pseudocode)
*Doküman Slayt 3'teki 7 adımlı akış:*

```text
1  Metin alanındaki yazıyı al
2  Baştaki ve sondaki boşlukları sil (trim)
3  Uzunluk 10–2.000 değilse hata göster
4  Metni /api/ozet/ adresine gönder (POST, JSON, CSRF Token)
5  Sunucudan gelen sonucu kontrol et (HTTP 200 / 400 / 502)
6  Üç maddeyi ekranda göster (textContent, replaceChildren)
7  Hata varsa anlaşılır mesaj yaz
```

---

## 4. Kullanılan Araçlar ve Görevleri
* **HTML5:** Sayfanın anlamsal iskeletini, metin alanını (`<textarea id="metin">`), butonu (`<button id="ozetle">`) ve sonuç listesini (`<ul id="sonuc">`) tanımlar.
* **Bootstrap 5:** Arayüzün modern, şık ve mobil uyumlu (responsive) görünmesini sağlar; kart, rozet, form ve buton sınıflarını sunar.
* **JavaScript (Vanilla JS):** Kullanıcı etkileşimlerini dinler (`addEventListener`), istemci tarafı karakter doğrulaması yapar, CSRF token ile `/api/ozet/` adresine asenkron `fetch` (POST) isteği gönderir ve yanıtı DOM'a güvenle basar.
* **Django / Python:** Sunucu tarafında isteği karşılar, istemciye güvenmeksizin bağımsız tip ve karakter doğrulaması yapar, LLM servisini yönetir ve HTTP yanıtlarını (`JsonResponse`) üretir.
* **LLM API (OpenAI GPT-4.1-mini):** Gönderilen metni işleyen, yapılandırılmış (structured) JSON formatında 3 maddelik özet üreten yapay zekâ servisidir.
* **VS Code / Antigravity:** Kodların yazıldığı, refactor edildiği ve test edildiği geliştirme ortamıdır.
* **Tarayıcı Geliştirici Araçları (DevTools):** Ağ (Network) sekmesinde HTTP durum kodlarının (200, 400, 502), JSON yüklerinin ve konsol hatalarının incelenmesini sağlar.

---

## 5. Proje Dosya Ağacı

```text
yiido proje/
├── manage.py                   # Django yönetim ve çalıştırma betiği
├── config/                     # Proje yapılandırma paketi
│   ├── __init__.py
│   ├── settings.py             # Django ayarları, statik ve şablon dizinleri
│   ├── urls.py                 # Kök URL yönlendirmeleri
│   ├── wsgi.py                 # WSGI sunucu arabirimi
│   └── asgi.py                 # ASGI sunucu arabirimi
├── ozet/                       # Ana uygulama paketi
│   ├── __init__.py
│   ├── apps.py                 # Uygulama meta tanımları
│   ├── models.py               # Veri modelleri
│   ├── admin.py                # Yönetim paneli ayarları
│   ├── views.py                # index görünümü ve /api/ozet/ görünümü (HTTP 400/200/502)
│   ├── urls.py                 # Uygulama URL haritası
│   ├── services.py             # OpenAI istemcisi (timeout, retry) ve kontrol_et() fonksiyonu
│   └── tests.py                # 17 adet birim ve entegrasyon testi
├── templates/
│   └── index.html              # Bootstrap destekli özetleme arayüzü
├── static/
│   ├── app.js                  # Tarayıcı etkileşim, fetch ve DOM yönetim kodu
│   ├── css/
│   │   └── style.css           # Özel CSS stilleri ve renk paleti
│   └── js/
│       └── app.js              # Statik kütüphane yedeği
├── .env.example                # Çevre değişkenleri şablonu (Gizli anahtar içermez)
├── requirements.txt            # Python bağımlılıkları listesi
├── proje_colab.ipynb           # Google Colab üzerinde çalıştırma notebook'u
├── teslim_raporu.md            # Ödev teslim metinleri ve AI Prompt kayıtları
└── README.md                   # Kapsamlı proje dokümantasyonu
```

---

## 6. Güvenlik, Hata Yönetimi ve Mimari Kararlar

1. **CSRF Koruması:** İstemci, Django'nun `{% csrf_token %}` etiketiyle ürettiği jetonu okuyarak HTTP isteğinde `X-CSRFToken` başlığıyla iletir.
2. **Çift Katmanlı Doğrulama:** İstemci tarafında `trim()` yapılarak yapılan uzunluk kontrolünün aynısı `views.py` içinde de bağımsız olarak tekrarlanır.
3. **XSS Koruması:** LLM çıktısı asla `innerHTML` ile sayfaya eklenmez. `document.createElement("li")` ve `textContent` kullanılarak kötü niyetli betik enjeksiyonları önlenir.
4. **Timeout ve Retry:** Dış yapay zekâ servisine yapılan çağrılarda en çok **15 saniye** bekleme süresi (`timeout=15.0`) ve ağ kopmalarına karşı en fazla **1 otomatik yeniden deneme** (`max_retries=1`) tanımlanmıştır.
5. **JSON Şeması ve Tip Doğrulaması (`kontrol_et`):** Model yanıtının sözlük tipinde olması, sadece `{"maddeler"}` anahtarını içermesi, liste boyutunun kesinlikle 3 olması ve her maddenin boş olmayan bir metin olması şart koşulmuştur. Herhangi bir sapmada kontrollü `ValueError` üretilir ve istemciye **HTTP 502** döndürülür.

---

## 7. Kurulum ve Çalıştırma Adımları

### A. Yerel Ortamda Çalıştırma (Windows / macOS / Linux)

1. **Projeyi Açın ve Bağımlılıkları Kurun:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Çevre Değişkenlerini Tanımlayın:**
   `.env.example` dosyasını `.env` adıyla kopyalayınız ve OpenAI API anahtarınızı giriniz:
   ```bash
   cp .env.example .env
   ```
   *(Windows PowerShell için: `Copy-Item .env.example .env`)*

   `.env` dosyasını bir metin düzenleyici ile açıp düzenleyin:
   ```env
   OPENAI_API_KEY=sk-proj-gercek_anahtariniz_buraya
   DJANGO_SECRET_KEY=gizli_django_anahtari
   DJANGO_DEBUG=True
   ```

3. **Veritabanı Tablolarını Oluşturun (Migrate):**
   ```bash
   python manage.py migrate
   ```

4. **Birim Testlerini Çalıştırın:**
   ```bash
   python manage.py test -v 2
   ```
   *(Tüm 17 testin `OK` olarak geçtiğini göreceksiniz.)*

5. **Geliştirme Sunucusunu Başlatın:**
   ```bash
   python manage.py runserver
   ```

6. **Uygulamayı Test Edin:**
   Tarayıcınızda [http://127.0.0.1:8000/](http://127.0.0.1:8000/) adresine gidin.
   * Metin alanına "Örnek Metin Doldur" butonuna basarak veya kendi metninizi yapıştırarak metin girin.
   * "Özetle" butonuna tıklayarak modelin oluşturduğu 3 maddeyi inceleyin.

---

### B. Google Colab Üzerinde Çalıştırma
Ödev kılavuzunda yer alan Google Colab gereksinimi için proje kökünde hazır `proje_colab.ipynb` notebook'u sunulmuştur. Colab ortamında:
1. `proje_colab.ipynb` dosyasını Google Colab'a yükleyin.
2. Hücreleri sırasıyla çalıştırarak ortamı kurun ve yerel sunucuyu başlatın.

---

## 8. Test Senaryoları Özeti (`tests.py`)
| Test No | Senaryo | Beklenen Durum | Sonuç |
| :---: | :--- | :---: | :---: |
| 1 | Boş metin girişi (`""`) | HTTP 400 | Başarılı |
| 2 | Yalnızca boşluklardan oluşan metin (`"   "`) | HTTP 400 | Başarılı |
| 3 | 10 karakterden az metin (`"kısa"`) | HTTP 400 | Başarılı |
| 4 | 2.001 karakterlik metin (sınırı aşan) | HTTP 400 | Başarılı |
| 5 | Eksik alan veya geçersiz veri tipi | HTTP 400 | Başarılı |
| 6 | Geçerli metin ve kurallı 3 maddeli model yanıtı | HTTP 200 + 3 Madde | Başarılı |
| 7 | Bozuk JSON üreten model yanıtı | HTTP 502 | Başarılı |
| 8 | 3 yerine 2 veya 4 madde döndüren model yanıtı | HTTP 502 | Başarılı |
| 9 | Dış servis zaman aşımı (`TimeoutError`) | HTTP 502 | Başarılı |
| 10 | GET isteği ile API çağrılması | HTTP 405 | Başarılı |
| 11 | `kontrol_et()` birim testleri (6 kenar durum) | ValueError | Başarılı |
| 12 | Ana sayfa şablon render testi | HTTP 200 | Başarılı |
