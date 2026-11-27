import json
import logging
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from .services import ai_ozet, kontrol_et

logger = logging.getLogger(__name__)


def index(request):
    """
    Ana sayfa şablonunu (templates/index.html) sunar.
    CSRF token içeren formu ve arayüz bileşenlerini yükler.
    """
    return render(request, "index.html")


@require_POST
def ozet(request):
    """
    Özetleme isteğini karşılayan API görünümü.
    
    1. İstemci tarafındaki kontrole güvenmeksizin sunucu tarafında veri tipi
       ve 10-2.000 karakter sınırını doğrular.
    2. Geçersiz isteklerde HTTP 400 döner.
    3. Geçerli metni LLM servisine iletir (services.ai_ozet).
    4. Gelen yanıtı yapısal kurallara göre denetler (services.kontrol_et).
    5. Başarılı ise HTTP 200 ile {"maddeler": [...], "paragraf": "..."},
       herhangi bir servis veya doğrulama aksamasında HTTP 502 ile kontrollü hata döner.
    """
    try:
        veri = json.loads(request.body)
        metin = veri["metin"]
        
        # Tip doğrulaması
        if not isinstance(metin, str):
            raise ValueError("Gönderilen veri metin (string) tipinde olmalıdır.")
        
        # Boşlukları temizleme
        metin = metin.strip()
        
        # 10 - 2.000 karakter kabul ölçütü kontrolü
        if not (10 <= len(metin) <= 2000):
            raise ValueError("Metin uzunluğu 10 ile 2.000 karakter arasında olmalıdır.")
            
    except (ValueError, KeyError, TypeError, json.JSONDecodeError) as err:
        return JsonResponse({"hata": f"Geçersiz metin: {str(err)}"}, status=400)

    # Yapay zekâ servisi çağrısı ve doğrulama
    try:
        ham_yanit = ai_ozet(metin)
        maddeler = kontrol_et(ham_yanit)

        # Paragraf özetini güvenle al veya maddelerden birleştir
        paragraf = ""
        try:
            parsed = json.loads(ham_yanit)
            if isinstance(parsed, dict) and "paragraf" in parsed and isinstance(parsed["paragraf"], str):
                paragraf = parsed["paragraf"].strip()
        except Exception:
            pass

        if not paragraf:
            paragraf = " ".join(maddeler)

        return JsonResponse({
            "maddeler": maddeler,
            "paragraf": paragraf
        }, status=200)

    except Exception as e:
        logger.error("AI özetleme işlemi sırasında hata oluştu: %s", e)
        return JsonResponse({"hata": "Özet şu anda üretilemedi"}, status=502)
