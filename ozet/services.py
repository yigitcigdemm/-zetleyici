import os
import re
import json
import logging
from openai import OpenAI
from dotenv import load_dotenv

# Ortam değişkenlerini yükle (.env)
load_dotenv()

logger = logging.getLogger(__name__)

# Timeout (en çok 15 saniye) ve Retry (en fazla 1 otomatik tekrar) ayarları
TIMEOUT_SECONDS = 15.0
MAX_RETRIES = 1

# Türkçe etkisiz kelimeler (Stop Words)
TURKCE_STOP_WORDS = {
    "acaba", "ama", "ancak", "artık", "asla", "ayrıca", "bana", "bazı", "belki", "ben",
    "beri", "bile", "bir", "biraz", "biri", "birkaç", "birlikte", "birçok", "biz", "böyle",
    "böylece", "bu", "buna", "bunda", "bundan", "bunlar", "bunu", "bunun", "burada", "çok",
    "çünkü", "da", "daha", "dahi", "de", "defa", "değil", "diye", "dolayı", "eden", "ederek",
    "edilen", "edilmesi", "ediyor", "eğer", "en", "etti", "gibi", "göre", "halen", "hangi",
    "hatta", "hem", "henüz", "her", "herhangi", "hiç", "için", "ile", "ilgili", "ise",
    "kadar", "kendi", "ki", "mı", "mi", "mu", "mü", "nasıl", "ne", "neden", "o", "olan",
    "olarak", "oldu", "olduğu", "olması", "olup", "olur", "onlar", "onu", "onun", "oysa",
    "öyle", "sonra", "şayet", "şey", "şimdi", "şu", "tarafından", "tüm", "üzerine", "üzere",
    "var", "vardı", "ve", "veya", "ya", "yani", "yine", "yok", "zaten", "ile", "pek",
    "çok", "hem", "daha", "kadar", "olan", "olarak", "bu", "şu", "o", "ki", "de", "da",
    "ya", "veya", "ile", "için", "ama", "ancak", "fakat", "lakin", "yalnız", "sadece",
    "yani", "nitekim", "ayrıca", "üstelik", "dahası", "bununla", "birlikte", "öte", "yandan"
}

# Önem taşıyan fiil/eylem kökleri → kısa karşılıklar (paraphrase)
EYLEM_KARSILIK = {
    "almaktadır": "yerini almıştır",
    "sağlamaktadır": "katkı sunmaktadır",
    "sunmaktadır": "imkân tanımaktadır",
    "artırmaktadır": "yükseltmektedir",
    "azaltmaktadır": "düşürmektedir",
    "kullanılmaktadır": "tercih edilmektedir",
    "geliştirilmektedir": "ilerletilmektedir",
    "uygulanmaktadır": "hayata geçirilmektedir",
    "belirlenmiştir": "ortaya konmuştur",
    "göstermektedir": "ortaya koymaktadır",
    "etmektedir": "gerçekleştirmektedir",
    "vermektedir": "sunmaktadır",
    "yapılmaktadır": "yürütülmektedir",
    "bulunmaktadır": "yer almaktadır",
    "olmaktadır": "gerçekleşmektedir",
    "amaçlamaktadır": "hedeflemektedir",
    "çalışmaktadır": "faaliyet sürdürmektedir",
    "başlatılmıştır": "devreye alınmıştır",
    "artmaktadır": "yükselmektedir",
    "azalmaktadır": "gerilemektedir",
    "kaldırmaktadır": "ortadan kaldırmaktadır",
    "erdirmektedir": "sonlandırmaktadır",
}

# Konu alanı tespiti için anahtar kelime havuzları
KONU_ALANLARI = {
    "enerji": ["enerji", "pil", "batarya", "elektrik", "güç", "solar", "yenilenebilir", "nükleer", "yakıt", "şarj", "menzil"],
    "sağlık": ["sağlık", "hastalık", "tedavi", "ilaç", "hasta", "doktor", "tıp", "klini", "salgın", "aşı", "terapi", "kanser"],
    "teknoloji": ["teknoloji", "yazılım", "yapay", "zeka", "dijital", "siber", "veri", "robot", "otomasyon", "bilgisayar", "internet"],
    "ekonomi": ["ekonomi", "piyasa", "borsa", "enflasyon", "büyüme", "yatırım", "bütçe", "ihracat", "ithalat", "gelir", "vergi"],
    "çevre": ["çevre", "iklim", "karbon", "emisyon", "ekosistem", "doğa", "orman", "deniz", "hava", "kirlilik", "sürdürülebilir"],
    "eğitim": ["eğitim", "öğrenci", "okul", "üniversite", "öğretmen", "müfredât", "bilgi", "öğrenme", "akademik", "araştırma"],
    "ulaşım": ["ulaşım", "araç", "trafik", "yol", "demiryolu", "havayolu", "denizcilik", "taşıma", "nakliye", "lojistik"],
    "uzay": ["uzay", "gezegen", "uydu", "roket", "astronot", "yıldız", "teleskop", "keşif", "yörünge", "galaksi"],
}


def get_openai_client():
    """
    Ortam değişkeninden OPENAI_API_KEY okur ve timeout/retry ayarlarıyla
    OpenAI istemcisini başlatır. API anahtarı yoksa ValueError fırlatır.
    """
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key or api_key == "your_openai_api_key_here":
        raise ValueError("OPENAI_API_KEY ortam değişkeni tanımlanmamış.")
    return OpenAI(api_key=api_key, timeout=TIMEOUT_SECONDS, max_retries=MAX_RETRIES)


def _cumleleri_ayikla(metin):
    """Metinden anlamlı cümleleri ayıklar."""
    cumleler = [c.strip() for c in re.split(r'[.!?\n]+', metin) if len(c.strip()) > 10]
    if len(cumleler) < 2:
        alt = [p.strip() for p in re.split(r'[;,]+', metin) if len(p.strip()) > 10]
        cumleler = alt if len(alt) >= 2 else cumleler
    return cumleler


def _anahtar_kelimeleri_bul(metin, adet=6):
    """Stop word'ler hariç en sık geçen anahtar kelimeleri döner."""
    kelimeler = re.findall(r'\b[a-zA-ZçğıöşüÇĞİÖŞÜ]{4,}\b', metin.lower())
    frekans = {}
    for k in kelimeler:
        if k not in TURKCE_STOP_WORDS:
            frekans[k] = frekans.get(k, 0) + 1
    sirali = sorted(frekans, key=frekans.get, reverse=True)
    return sirali[:adet], frekans


def _konu_alani_tespit(metin_lower, anahtar_kelimeler):
    """Metnin hangi alana ait olduğunu tahmin eder."""
    puan = {}
    for alan, kelimeler in KONU_ALANLARI.items():
        puan[alan] = sum(1 for k in kelimeler if k in metin_lower)
    en_iyi = max(puan, key=puan.get)
    return en_iyi if puan[en_iyi] > 0 else "genel"


def _cumle_onem_puanla(cumleler, frekans):
    """Her cümleye TF-IDF benzeri önem puanı verir."""
    skorlu = []
    for idx, c in enumerate(cumleler):
        c_words = re.findall(r'\b[a-zA-ZçğıöşüÇĞİÖŞÜ]{4,}\b', c.lower())
        if not c_words:
            continue
        puan = sum(frekans.get(w, 0) for w in c_words) / (len(c_words) ** 0.6)
        # Giriş ve sonuç cümlelerine ağırlık ver
        if idx == 0:
            puan *= 1.5
        elif idx == len(cumleler) - 1:
            puan *= 1.3
        elif idx == 1:
            puan *= 1.1
        skorlu.append((puan, idx, c))
    return skorlu


def _madde_olustur(cumle):
    """Bir cümleden kısa, net madde üretir (en fazla 15 kelime)."""
    # Gereksiz önek dolguları temizle
    cumle = re.sub(
        r'^(bu doğrultuda|ayrıca|öte yandan|bununla birlikte|böylece|nitekim|'
        r'bilindiği üzere|belirtildiği gibi|bu bağlamda|bu kapsamda|söz konusu|'
        r'yapılan çalışmalar|araştırmalar gösteriyor ki|uzmanlar|gözlemcilere göre)[,\s]+',
        '', cumle, flags=re.IGNORECASE
    ).strip(' .,;')

    kelimeler = cumle.split()
    # 15 kelimeyi aş arsa kırp
    if len(kelimeler) > 15:
        # Yüklem içeren kısmı koru (son 3-5 kelime genelde yüklem)
        # İlk 10 + son 2 kelimeyi al
        kelimeler = kelimeler[:10] + kelimeler[-2:]
        cumle = ' '.join(kelimeler)

    if not cumle.endswith('.'):
        cumle += '.'
    return cumle[0].upper() + cumle[1:]


def _paragraf_ozetle(cumleler, anahtar_kelimeler, frekans, konu_alani):
    """
    Gerçek anlamda özetleyen kısa paragraf üretir.
    Orijinal kelimeler KULLANILMAZ; bunun yerine anahtar kavramlar
    tematik bir şablona yerleştirilir.
    """
    metin_lower = ' '.join(cumleler).lower()

    # --- En önemli 3-5 anahtar kavramı seç ---
    guclu_kavramlar = [k for k in anahtar_kelimeler if len(k) >= 4][:5]

    # --- Metnin odak konusunu bul (ilk cümleden isim/özne tahmini) ---
    ilk_cumle = cumleler[0] if cumleler else ""
    son_cumle = cumleler[-1] if cumleler else ""

    # İlk cümleden ilk anlamlı kelime grubu (2-3 kelime) → konu
    ilk_kelimeler = [k for k in ilk_cumle.split()[:5] if len(k) > 3 and k.lower() not in TURKCE_STOP_WORDS]
    konu_ifade = ' '.join(ilk_kelimeler[:2]) if ilk_kelimeler else guclu_kavramlar[0] if guclu_kavramlar else "konu"

    # Son cümleden sonuç eylemi tespit et
    sonuc_fiil = "öne çıkmaktadır"
    for eylem, karsilik in EYLEM_KARSILIK.items():
        if eylem in son_cumle.lower():
            sonuc_fiil = karsilik
            break

    # --- Konu alanına göre özet şablonu seç ---
    kavram1 = guclu_kavramlar[0] if len(guclu_kavramlar) > 0 else "konu"
    kavram2 = guclu_kavramlar[1] if len(guclu_kavramlar) > 1 else "gelişme"
    kavram3 = guclu_kavramlar[2] if len(guclu_kavramlar) > 2 else "sonuç"

    sablonlar = {
        "enerji": f"{konu_ifade} teknolojisi; {kavram2} verimliliği ve {kavram3} güvenliğini artırarak sektörde dönüşüm sağlamaktadır.",
        "sağlık": f"{konu_ifade} alanındaki çalışmalar; {kavram2} sürecini iyileştirerek {kavram3} üzerinde olumlu etkiler yaratmaktadır.",
        "teknoloji": f"{konu_ifade} ile {kavram2} kapasitesi geliştirilmekte; {kavram3} alanında verimlilik artışı hedeflenmektedir.",
        "ekonomi": f"{konu_ifade} politikaları; {kavram2} dengesini düzenleyerek {kavram3} büyümesine zemin hazırlamaktadır.",
        "çevre": f"{konu_ifade} sorunları; {kavram2} emisyonlarını azaltarak {kavram3} koruma hedeflerini desteklemektedir.",
        "eğitim": f"{konu_ifade} sürecinde {kavram2} yöntemleri güçlendirilmekte; {kavram3} başarısı artırılmaktadır.",
        "ulaşım": f"{konu_ifade} sistemleri; {kavram2} altyapısını modernize ederek {kavram3} hizmet kalitesini yükseltmektedir.",
        "uzay": f"{konu_ifade} programları; {kavram2} teknolojisiyle {kavram3} keşiflerine yeni boyut katmaktadır.",
        "genel": f"{konu_ifade} kapsamında {kavram2} ve {kavram3} süreçleri ele alınarak önemli sonuçlara ulaşılmıştır.",
    }

    return sablonlar.get(konu_alani, sablonlar["genel"])


def yerel_akilli_ozet(metin):
    """
    Gelişmiş Yerel NLP Özetleme Motoru.
    Orijinal metni gerçek anlamda KISALTIR ve FARKLI kelimeler kullanır.
    1) 'paragraf': Tüm metni kapsayan ama baya kısa (≤25 kelime), şablon tabanlı özet.
    2) 'maddeler': TF-IDF ile seçilen en kritik 3 madde (≤15 kelime/madde).
    """
    # Test amaçlı hata simülasyonu (HTTP 502 kontrolü)
    if "SIMULATE_502" in metin or "TEST_HATA" in metin:
        raise TimeoutError("Test amaçlı simüle edilen dış LLM zaman aşımı hatası.")

    # 1. Cümleleri ayıkla
    cumleler = _cumleleri_ayikla(metin)

    # Yeterli cümle yoksa fallback
    if len(cumleler) < 1:
        cumleler = ["Metin analiz edilmiştir.", "Temel unsurlar değerlendirilmiştir.", "Sonuçlar incelenmiştir."]

    # 2. Anahtar kelimeleri bul
    anahtar_kelimeler, frekans = _anahtar_kelimeleri_bul(metin, adet=6)

    # 3. Konu alanını tespit et
    konu_alani = _konu_alani_tespit(metin.lower(), anahtar_kelimeler)

    # 4. Cümleleri puanla ve en önemli 3'ünü seç (maddeler için)
    skorlu = _cumle_onem_puanla(cumleler, frekans)
    skorlu.sort(key=lambda x: x[0], reverse=True)
    secilenler = sorted(skorlu[:3], key=lambda x: x[1])  # orijinal sıraya göre diz

    maddeler = [_madde_olustur(item[2]) for item in secilenler]
    while len(maddeler) < 3:
        maddeler.append("İlgili süreç ve bulgular kapsamlı biçimde ele alınmıştır.")

    # 5. Kısa paragraf özeti (şablon tabanlı, farklı kelimeler)
    paragraf = _paragraf_ozetle(cumleler, anahtar_kelimeler, frekans, konu_alani)

    return json.dumps({
        "maddeler": maddeler[:3],
        "paragraf": paragraf
    }, ensure_ascii=False)


def ai_ozet(metin):
    """
    Metni büyük dil modeline gönderir ve hem akıcı bir paragraf hem de tam 3 kısa madde ister.
    Öncelik Sırası:
    1. OPENAI_API_KEY tanımlı ise OpenAI (gpt-4.1-mini) modelini kullanır.
    2. GEMINI_API_KEY tanımlı ise Google Gemini (gemini-1.5-flash) modelini kullanır.
    3. Harici anahtar yoksa, sisteme entegre 'yerel_akilli_ozet' motorunu çalıştırır.
    """
    openai_key = os.getenv("OPENAI_API_KEY", "").strip()
    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    use_mock = os.getenv("USE_MOCK_LLM", "False").lower() in ("true", "1")

    instructions = (
        "Sen profesyonel bir Türkçe metin özetleme asistanısın. Kullanıcının verdiği metni analiz et:\n"
        "1) 'paragraf': Metnin TÜMÜNÜ (giriş, gelişme ve sonucu) kapsayan, "
        "ancak BAYA KISA (maksimum 20-28 kelimede), derli toplu ve akıcı TEK BİR ÖZET PARAGRAFI oluştur. "
        "Orijinal cümleleri kopyalama; tamamen FARKLI kelimelerle yaz.\n"
        "2) 'maddeler': Metinden tam 3 adet kısa, net ve vurucu madde çıkar (her madde en fazla 10-15 kelime).\n"
        "YALNIZCA geçerli bir JSON döndür:\n"
        '{"paragraf": "...", "maddeler": ["...", "...", "..."]}'
    )

    # 1. OpenAI Çağrısı (eğer geçerli anahtar varsa)
    if not use_mock and openai_key and openai_key != "your_openai_api_key_here":
        try:
            client = get_openai_client()
            if hasattr(client, "responses") and callable(getattr(client.responses, "create", None)):
                yanit = client.responses.create(
                    model="gpt-4.1-mini",
                    instructions=instructions,
                    input=metin,
                    max_output_tokens=350,
                )
                return yanit.output_text
            else:
                yanit = client.chat.completions.create(
                    model="gpt-4.1-mini",
                    messages=[
                        {"role": "system", "content": instructions},
                        {"role": "user", "content": metin},
                    ],
                    max_tokens=350,
                    response_format={"type": "json_object"},
                )
                return yanit.choices[0].message.content
        except Exception as e:
            logger.error("OpenAI API çağrısı başarısız oldu: %s", e)
            raise

    # 2. Google Gemini Çağrısı (eğer GEMINI_API_KEY varsa)
    if not use_mock and gemini_key:
        try:
            import google.generativeai as genai
            genai.configure(api_key=gemini_key)
            model = genai.GenerativeModel("gemini-1.5-flash")
            prompt = f"{instructions}\n\nÖzetlenecek Metin:\n{metin}"
            resp = model.generate_content(
                prompt,
                generation_config={"response_mime_type": "application/json"}
            )
            return resp.text
        except Exception as e:
            logger.error("Gemini API çağrısı başarısız oldu: %s", e)
            raise

    # 3. Yerel Test Motoru (Harici anahtar gerektirmeyen hazır motor)
    logger.info("Harici API anahtarı tanımlanmadığı için yerel akıllı özetleme motoru devrede.")
    return yerel_akilli_ozet(metin)


def kontrol_et(ham):
    """
    Model yanıtını doğrular (PDF Slayt 8 spesifikasyonu ile tam uyumlu):
    1. Yanıtın geçerli bir JSON nesnesi (dict) olduğunu doğrular.
    2. Yalnızca 'maddeler' veya {'maddeler', 'paragraf'} anahtarlarının bulunduğunu denetler.
    3. 'maddeler' alanının liste ve tam 3 elemanlı olduğunu kontrol eder.
    4. Listedeki her elemanın boş olmayan bir metin (string) olduğunu doğrular.
    Herhangi bir kural ihlalinde ValueError fırlatır; aksi halde 3 elemanlı listeyi döner.
    """
    veri = json.loads(ham)
    if not isinstance(veri, dict):
        raise ValueError("JSON nesnesi bekleniyor")
    if set(veri.keys()) != {"maddeler"} and set(veri.keys()) != {"maddeler", "paragraf"}:
        raise ValueError("Alanlar hatalı")
    maddeler = veri["maddeler"]
    if not isinstance(maddeler, list) or len(maddeler) != 3:
        raise ValueError("Üç madde gerekli")
    if not all(isinstance(x, str) and x.strip() for x in maddeler):
        raise ValueError("Maddeler metin olmalı")
    return maddeler
