import json
from unittest.mock import patch
from django.test import TestCase, Client
from django.urls import reverse
from .services import kontrol_et


class MetinOzetlemeApiTests(TestCase):
    """
    AI ve Web Uygulama Geliştirme (YBS 457) dersi Slayt 10 kabul ölçütleri
    ve API hata yönetimi testleri.
    """

    def setUp(self):
        self.client = Client()
        self.api_url = reverse("api_ozet")
        self.gecerli_metin = "Bu metin tam olarak geçerli bir Türkçe test içeriğidir ve enerji tasarrufu hakkındadır."

    # --- Test 1: Boş metin ve yalnızca boşluk içeren metin kontrolü (HTTP 400) ---
    def test_bos_metin_http_400_dondurur(self):
        """Boş metin gönderildiğinde HTTP 400 dönmelidir."""
        yanit = self.client.post(
            self.api_url,
            data=json.dumps({"metin": ""}),
            content_type="application/json",
        )
        self.assertEqual(yanit.status_code, 400)
        self.assertIn("hata", yanit.json())

    def test_sadece_bosluk_icerigi_http_400_dondurur(self):
        """Yalnızca boşluklardan oluşan metin trim() sonrası <10 olacağından HTTP 400 dönmelidir."""
        yanit = self.client.post(
            self.api_url,
            data=json.dumps({"metin": "                "}),
            content_type="application/json",
        )
        self.assertEqual(yanit.status_code, 400)
        self.assertIn("hata", yanit.json())

    # --- Test 2: Karakter sınırı kontrolleri (10 ve 2.000 sınırları) ---
    def test_10_karakterden_kisa_metin_http_400_dondurur(self):
        """10 karakterden kısa girişler reddedilmeli ve HTTP 400 dönmelidir."""
        yanit = self.client.post(
            self.api_url,
            data=json.dumps({"metin": "kısa"}),
            content_type="application/json",
        )
        self.assertEqual(yanit.status_code, 400)
        self.assertIn("hata", yanit.json())

    def test_2001_karakter_metin_http_400_dondurur(self):
        """2.001 karakterlik (sınırı 1 aşan) metin reddedilmeli ve HTTP 400 dönmelidir."""
        uzun_metin = "A" * 2001
        yanit = self.client.post(
            self.api_url,
            data=json.dumps({"metin": uzun_metin}),
            content_type="application/json",
        )
        self.assertEqual(yanit.status_code, 400)
        self.assertIn("hata", yanit.json())

    def test_gecersiz_veri_tipi_veya_eksik_alan_http_400_dondurur(self):
        """Metin alanı olmayan veya string olmayan veriler HTTP 400 dönmelidir."""
        # Eksik anahtar
        yanit1 = self.client.post(
            self.api_url,
            data=json.dumps({"yanlis_anahtar": "veri"}),
            content_type="application/json",
        )
        self.assertEqual(yanit1.status_code, 400)

        # Sayısal veri (string değil)
        yanit2 = self.client.post(
            self.api_url,
            data=json.dumps({"metin": 1234567890123}),
            content_type="application/json",
        )
        self.assertEqual(yanit2.status_code, 400)

    # --- Test 3: Geçerli 3 maddelik başarılı yanıt (HTTP 200) ---
    @patch("ozet.views.ai_ozet")
    def test_gecerli_istek_ve_3_madde_http_200_dondurur(self, mock_ai_ozet):
        """Model geçerli 3 maddeli JSON ürettiğinde HTTP 200 ve 'maddeler' listesi dönmelidir."""
        mock_ai_ozet.return_value = json.dumps({
            "maddeler": [
                "Konutlarda yalıtım için düşük faizli yeşil kredi sağlanacak.",
                "A sınıfı yerli beyaz eşyalarda KDV indirimi uygulanacak.",
                "Sanayi tesislerinde atık ısı geri kazanım projelerine hibe verilecek."
            ]
        })

        yanit = self.client.post(
            self.api_url,
            data=json.dumps({"metin": self.gecerli_metin}),
            content_type="application/json",
        )
        self.assertEqual(yanit.status_code, 200)
        veri = yanit.json()
        self.assertIn("maddeler", veri)
        self.assertEqual(len(veri["maddeler"]), 3)
        self.assertEqual(veri["maddeler"][0], "Konutlarda yalıtım için düşük faizli yeşil kredi sağlanacak.")

    # --- Test 4: Bozuk JSON veya model şeması hatası (HTTP 502) ---
    @patch("ozet.views.ai_ozet")
    def test_bozuk_json_yaniti_http_502_dondurur(self, mock_ai_ozet):
        """Model geçersiz JSON karakter dizisi ürettiğinde kontrollü HTTP 502 dönmelidir."""
        mock_ai_ozet.return_value = "{ bu geçerli bir json değil: "

        yanit = self.client.post(
            self.api_url,
            data=json.dumps({"metin": self.gecerli_metin}),
            content_type="application/json",
        )
        self.assertEqual(yanit.status_code, 502)
        self.assertEqual(yanit.json(), {"hata": "Özet şu anda üretilemedi"})

    @patch("ozet.views.ai_ozet")
    def test_eksik_veya_fazla_madde_sayisi_http_502_dondurur(self, mock_ai_ozet):
        """Model 3 yerine 2 veya 4 madde döndürdüğünde doğrulama hata vermeli ve HTTP 502 dönmelidir."""
        # 2 madde (eksik)
        mock_ai_ozet.return_value = json.dumps({
            "maddeler": ["Madde 1", "Madde 2"]
        })
        yanit = self.client.post(
            self.api_url,
            data=json.dumps({"metin": self.gecerli_metin}),
            content_type="application/json",
        )
        self.assertEqual(yanit.status_code, 502)
        self.assertEqual(yanit.json(), {"hata": "Özet şu anda üretilemedi"})

    # --- Test 5: Dış servis hatası / Zaman aşımı (HTTP 502) ---
    @patch("ozet.views.ai_ozet")
    def test_dis_servis_zaman_asimi_veya_istisnasi_http_502_dondurur(self, mock_ai_ozet):
        """Dış LLM API'si zaman aşımına uğradığında veya hata fırlattığında HTTP 502 dönmelidir."""
        mock_ai_ozet.side_effect = TimeoutError("Dış LLM servisi 15 saniyede yanıt vermedi.")

        yanit = self.client.post(
            self.api_url,
            data=json.dumps({"metin": self.gecerli_metin}),
            content_type="application/json",
        )
        self.assertEqual(yanit.status_code, 502)
        self.assertEqual(yanit.json(), {"hata": "Özet şu anda üretilemedi"})

    # --- Test 6: HTTP Metot Kısıtlaması (require_POST) ---
    def test_get_istegi_http_405_dondurur(self):
        """API yalnızca POST kabul eder; GET istekleri HTTP 405 Method Not Allowed almalıdır."""
        yanit = self.client.get(self.api_url)
        self.assertEqual(yanit.status_code, 405)


class ServisDogrulamaBirimTests(TestCase):
    """
    services.kontrol_et fonksiyonuna ait birim testleri (PDF Slayt 8).
    """

    def test_kontrol_et_basarili(self):
        ham = json.dumps({"maddeler": ["Madde 1", "Madde 2", "Madde 3"]})
        sonuc = kontrol_et(ham)
        self.assertEqual(len(sonuc), 3)
        self.assertEqual(sonuc, ["Madde 1", "Madde 2", "Madde 3"])

    def test_kontrol_et_sozluk_disi_tip(self):
        with self.assertRaises(ValueError):
            kontrol_et(json.dumps(["liste", "değil", "obje"]))

    def test_kontrol_et_hatali_alan_adi(self):
        with self.assertRaises(ValueError):
            kontrol_et(json.dumps({"ozet_maddeleri": ["1", "2", "3"]}))

    def test_kontrol_et_fazla_alan(self):
        with self.assertRaises(ValueError):
            kontrol_et(json.dumps({"maddeler": ["1", "2", "3"], "ekstra": 123}))

    def test_kontrol_et_hatali_madde_uzunlugu(self):
        with self.assertRaises(ValueError):
            kontrol_et(json.dumps({"maddeler": ["1", "2"]}))
        with self.assertRaises(ValueError):
            kontrol_et(json.dumps({"maddeler": ["1", "2", "3", "4"]}))

    def test_kontrol_et_bos_madde_icerigi(self):
        with self.assertRaises(ValueError):
            kontrol_et(json.dumps({"maddeler": ["Madde 1", "", "Madde 3"]}))
        with self.assertRaises(ValueError):
            kontrol_et(json.dumps({"maddeler": ["Madde 1", "   ", "Madde 3"]}))


class IndexSayfasiTests(TestCase):
    """
    Ana sayfa (templates/index.html) görünüm testleri.
    """

    def test_index_sayfasi_200_ve_template_kullanir(self):
        yanit = self.client.get(reverse("index"))
        self.assertEqual(yanit.status_code, 200)
        self.assertTemplateUsed(yanit, "index.html")
        self.assertContains(yanit, 'id="metin"')
        self.assertContains(yanit, 'id="ozetle"')
        self.assertContains(yanit, 'id="sonuc"')
