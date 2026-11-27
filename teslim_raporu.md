# WEB PROGRAMLAMA DERSİ – UYGULAMA ÖDEVİ TESLİM BELGESİ (GÜZ 2026)

**Öğrenci Adı Soyadı:** Yiğit Emir CENGİZ  
**Ders:** WEB PROGRAMLAMA DERSİ – UYGULAMA ÖDEVİ-Güz-2026 (YBS 457)  
**Öğretim Üyesi:** Doç. Dr. Zühre AYDIN  
**Konu:** Yapay Zekâ Destekli (Vibe Coding) Metin Özetleme Web Uygulaması  

---

## BÖLÜM 1: Kullanılan Teknolojiler ve Görevleri (5–6 Cümlelik Değerlendirme)

Bu projede kullanıcıdan alınan metinlerin yapay zekâ ile 3 maddede özetlenmesini sağlayan modern, modüler ve güvenli bir web mimarisi kurulmuştur. Arayüz tarafında **HTML5** sayfanın anlamsal iskeletini ve girdi bileşenlerini oluştururken, **Bootstrap 5** bileşenleri uygulamanın duyarlı (responsive) ve estetik görünmesini sağlamıştır. İstemci tarafında **JavaScript**, kullanıcı etkileşimlerini yöneterek 10–2.000 karakterlik kabul kriteri denetimini gerçekleştirmiş ve CSRF güvenlik jetonuyla birlikte asenkron HTTP POST isteklerini sunucuya iletmiştir. Sunucu katmanında **Django ve Python**, gelen veriyi istemciye bağımlı kalmaksızın çift katmanlı doğrulamaya tabi tutmuş ve uç noktaları (`/api/ozet/`) yönetmiştir. Yapay zekâ entegrasyonunda **OpenAI LLM API**, yapılandırılmış JSON şeması talimatıyla metni özetlemiş; arka uçta çalışan `kontrol_et` fonksiyonu ise model yanıtının tam 3 maddelik veri bütünlüğünü doğrulayarak sistemi dış servis anomalilerine karşı dirençli kılmıştır.

---

## BÖLÜM 2: Vibe Coding Geliştirme Sürecinde Kullanılan Yapay Zekâ Komutları (Promptlar)

*Ders slaytı Slayt 11 formatına uygun olarak geliştirme sırasında kullanılan 3 aşamalı prompt ve karar kayıtları aşağıdadır:*

### Prompt 1: İstemci Tarafı Giriş Doğrulaması ve Güvenlik
* **Amaç:** Boşluk karakterlerinden oluşan girişlerin engellenmesi ve XSS açıklarının önlenmesi.
* **Yapay Zekâya Verilen Komut (Prompt):**  
  > *"Bu JavaScript kodunda kullanıcının yalnızca boşluk tuşuna basarak metin göndermesini istemiyorum. Giriş kontrolünü `trim()` kullanarak 10 ile 2.000 karakter arasında olacak şekilde yeniden yaz. Ayrıca modelden dönen yanıtı sayfaya basarken `innerHTML` yerine XSS açığı oluşturmayacak güvenli DOM metotlarını (`textContent`, `replaceChildren`) kullan."*
* **Yapay Zekâ Önerisi:**  
  Metin değeri `.trim()` edildikten sonra `uzunluk < 10 || uzunluk > 2000` şartı eklendi. Liste temizliği için `sonucListesi.replaceChildren()` ve madde gösterimi için `document.createElement("li")` üzerine `.textContent` ataması önerildi.
* **Karar:** Kabul edildi.
* **Gerekçe:** Yalnızca boşluk içeren metinlerin sunucuya gitmesi engellendi ve kullanıcı girdisinin HTML enjeksiyonuna neden olması tamamen önlendi.
* **Doğrulama:** Tarayıcı konsolunda ve test senaryolarında boşluk girişlerinin anında engellendiği görüldü.

---

### Prompt 2: Django Sunucu Tarafı Güvenlik ve Hata Yönetimi
* **Amaç:** İstemci denetimine güvenmeksizin sunucuda çift katmanlı kontrol ve HTTP 400/502 hata kodlarının ayrıştırılması.
* **Yapay Zekâya Verilen Komut (Prompt):**  
  > *"Django `views.py` içinde `/api/ozet/` endpoint'ini yaz. İstemciden gelen `metin` alanını `json.loads(request.body)` ile al. `isinstance` ile string kontrolü yap, `strip()` sonrası 10-2.000 karakter aralığında değilse HTTP 400 JsonResponse döndür. LLM çağrısı veya doğrulama patlarsa HTTP 502 ile {'hata': 'Özet şu anda üretilemedi'} mesajı dön."*
* **Yapay Zekâ Önerisi:**  
  `@require_POST` dekoratörü eklendi. Girdi doğrulama bloğu `try-except (ValueError, KeyError, TypeError)` ile izole edilerek 400 kodu döndürüldü; servis çağrısı ise genel `except Exception` bloğunda yakalanarak 502 kodu ile eşleştirildi.
* **Karar:** Kabul edildi.
* **Gerekçe:** RFC HTTP standartlarına uygun olarak istemci hataları (400) ile dış servis hataları (502) birbirinden net biçimde ayrıldı.
* **Doğrulama:** `python manage.py test` komutuyla 400 ve 502 testleri başarıyla doğrulandı.

---

### Prompt 3: Model Çıktısı Doğrulama Fonksiyonu (`services.py`)
* **Amaç:** LLM halüsinasyonlarını ve beklenmeyen JSON yapılarını filtreleyen katı doğrulama algoritması oluşturma.
* **Yapay Zekâya Verilen Komut (Prompt):**  
  > *"OpenAI API'sinden gelen ham yanıtı denetleyen `kontrol_et(ham)` Python fonksiyonunu yaz. Gelen metin geçerli bir JSON olmalı, yalnızca `maddeler` anahtarına sahip bir sözlük içermeli, bu anahtarın değeri tam 3 elemanlı bir liste olmalı ve listenin her elemanı boş olmayan bir string olmalı. Aksi takdirde açıklayıcı `ValueError` fırlat."*
* **Yapay Zekâ Önerisi:**  
  `set(veri.keys()) != {'maddeler'}` küme kontrolü ve `all(isinstance(x, str) and x.strip() for x in maddeler)` jeneratör ifadesiyle fonksiyon kodlandı.
* **Karar:** Kabul edildi.
* **Gerekçe:** Model 2 veya 4 madde döndürdüğünde ya da string dışı bir tip ürettiğinde uygulamanın bunu tespit edip kullanıcıya hatalı veri sunması engellendi.
* **Doğrulama:** `ServisDogrulamaBirimTests` sınıfında 6 farklı kenar durum test edilerek %100 başarı sağlandı.

---

## BÖLÜM 3: Ekran Görüntüleri ve Test Sonuçları Referansı

Uygulamanın çalıştırma çıktısı ve test sonuçları:
```text
Creating test database for alias 'default'...
Found 17 test(s).
...
Ran 17 tests in 0.064s

OK
```
Tüm kabul ölçütleri eksiksiz karşılanmış, 17/17 test başarıyla tamamlanmıştır.
