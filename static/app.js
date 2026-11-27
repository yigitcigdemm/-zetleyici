/**
 * static/app.js
 * AI ve Web Uygulama Geliştirme - Slayt 5, 8 & 9 gereksinimleriyle tam uyumlu istemci kodu.
 * Hem Tek Paragraf Özetini hem de 3 Maddelik Özeti güvenle ekrana basar.
 * 100 adet örnek makale arasından rastgele seçim yapabilir.
 */

document.addEventListener("DOMContentLoaded", () => {
    const metinAlani = document.querySelector("#metin");
    const ozetleButonu = document.querySelector("#ozetle");
    const sonucListesi = document.querySelector("#sonuc");
    const karakterSayisiSpan = document.querySelector("#karakterSayisi");
    const ornekMetinButon = document.querySelector("#ornekMetinButon");
    const secilenMakaleBilgi = document.querySelector("#secilenMakaleBilgi");
    const hataKutusu = document.querySelector("#hataKutusu");
    const hataMesaji = document.querySelector("#hataMesaji");
    const durumRozeti = document.querySelector("#durumRozeti");
    const butonMetin = document.querySelector("#butonMetin");
    const butonIkon = document.querySelector("#butonIkon");
    const yukleniyorSpinner = document.querySelector("#yukleniyorSpinner");
    const paragrafKutusu = document.querySelector("#paragrafKutusu");
    const paragrafMetni = document.querySelector("#paragrafMetni");
    const maddelerBaslik = document.querySelector("#maddelerBaslik");

    // Dinamik karakter sayacı
    function sayaciGuncelle() {
        const uzunluk = metinAlani.value.length;
        if (karakterSayisiSpan) {
            karakterSayisiSpan.textContent = uzunluk.toLocaleString("tr-TR");
        }
        if (uzunluk > 0 && (uzunluk < 10 || uzunluk > 2000)) {
            metinAlani.classList.add("is-invalid");
            metinAlani.classList.remove("is-valid");
        } else if (uzunluk >= 10 && uzunluk <= 2000) {
            metinAlani.classList.remove("is-invalid");
            metinAlani.classList.add("is-valid");
        } else {
            metinAlani.classList.remove("is-invalid", "is-valid");
        }
    }

    metinAlani.addEventListener("input", sayaciGuncelle);

    // 100 Adet Zengin Türkçe Makale arasından rastgele seçim
    if (ornekMetinButon) {
        ornekMetinButon.addEventListener("click", () => {
            if (window.ORNEK_METINLER && Array.isArray(window.ORNEK_METINLER) && window.ORNEK_METINLER.length > 0) {
                const rastgele = window.ORNEK_METINLER[Math.floor(Math.random() * window.ORNEK_METINLER.length)];
                metinAlani.value = rastgele.metin;
                sayaciGuncelle();
                hataGizle();

                if (secilenMakaleBilgi) {
                    secilenMakaleBilgi.textContent = `Yüklendi: "${rastgele.baslik}" (${rastgele.kategori} - #${rastgele.id})`;
                    secilenMakaleBilgi.classList.remove("d-none");
                }
            } else {
                // Yedek varsayılan metin
                metinAlani.value = "T.C. Enerji ve Tabii Kaynaklar Bakanlığı Ulusal Enerji Verimliliği Eylem Planı kapsamında sanayi ve konutlarda sürdürülebilir enerji tüketimini hedefleyen dönüşüm başlatılmıştır. Konutlarda ısı yalıtımı yaptıran vatandaşlara düşük faizli yeşil kredi imkânı sunulmaktadır. Organize Sanayi Bölgelerinde atık ısı geri kazanım sistemlerini kuran işletmelere hibe desteği verilerek yıllık elektrik tüketiminde en az %20 tasarruf hedeflenmektedir.";
                sayaciGuncelle();
                hataGizle();
            }
        });
    }

    function hataGoster(mesaj) {
        if (hataKutusu && hataMesaji) {
            hataMesaji.textContent = mesaj;
            hataKutusu.classList.remove("d-none");
        }
        if (durumRozeti) {
            durumRozeti.className = "badge bg-danger-subtle text-danger";
            durumRozeti.textContent = "Hata Oluştu";
        }
        if (paragrafKutusu) paragrafKutusu.classList.add("d-none");
        if (maddelerBaslik) maddelerBaslik.classList.add("d-none");
    }

    function hataGizle() {
        if (hataKutusu) {
            hataKutusu.classList.add("d-none");
        }
    }

    function yukleniyorDurumu(aktif) {
        if (aktif) {
            ozetleButonu.disabled = true;
            if (butonMetin) butonMetin.textContent = "Özet Çıkarılıyor...";
            if (butonIkon) butonIkon.classList.add("d-none");
            if (yukleniyorSpinner) yukleniyorSpinner.classList.remove("d-none");
            if (durumRozeti) {
                durumRozeti.className = "badge bg-warning-subtle text-warning";
                durumRozeti.textContent = "Model İşliyor...";
            }
        } else {
            ozetleButonu.disabled = false;
            if (butonMetin) butonMetin.textContent = "Özetle (Paragraf ve 3 Madde)";
            if (butonIkon) butonIkon.classList.remove("d-none");
            if (yukleniyorSpinner) yukleniyorSpinner.classList.add("d-none");
        }
    }

    // PDF Slayt 5 & 9: Düğmeye basılınca sunucuya istek gönderilmesi
    ozetleButonu.addEventListener("click", async () => {
        hataGizle();
        const metin = metinAlani.value.trim();

        // 1. İstemci Tarafı Doğrulaması (10 - 2.000 karakter)
        if (!metin || metin.length < 10) {
            hataGoster("Lütfen en az 10 karakterden oluşan anlamlı bir metin giriniz.");
            metinAlani.focus();
            return;
        }

        if (metin.length > 2000) {
            hataGoster("Metin uzunluğu en fazla 2.000 karakter olabilir. (Şu an: " + metin.length + " karakter)");
            metinAlani.focus();
            return;
        }

        // 2. CSRF Token Alımı (Django güvenlik kontrolü)
        const tokenInput = document.querySelector("[name=csrfmiddlewaretoken]");
        const token = tokenInput ? tokenInput.value : "";

        yukleniyorDurumu(true);

        try {
            // 3. fetch ile POST isteği gönderme
            const cevap = await fetch("/api/ozet/", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "X-CSRFToken": token
                },
                body: JSON.stringify({ metin })
            });

            const veri = await cevap.json();

            // 4. PDF Slayt 9: Güvenli DOM Güncellemesi (replaceChildren ve textContent)
            sonucListesi.replaceChildren();

            if (!cevap.ok) {
                // Sunucu kaynaklı hata (HTTP 400 veya HTTP 502)
                const hataYazisi = veri.hata || "İşlem sırasında beklenmeyen bir hata oluştu.";
                hataGoster(hataYazisi);

                const li = document.createElement("li");
                li.className = "list-group-item text-danger py-3 border-0";
                li.textContent = hataYazisi;
                sonucListesi.appendChild(li);
                return;
            }

            // 5. Başarılı Sonuç:
            // A. Tek Paragraf Özeti Gösterimi
            if (veri.paragraf && paragrafKutusu && paragrafMetni) {
                paragrafMetni.textContent = veri.paragraf;
                paragrafKutusu.classList.remove("d-none");
            } else if (paragrafKutusu) {
                paragrafKutusu.classList.add("d-none");
            }

            // B. Tam 3 Madde Gösterimi
            if (Array.isArray(veri.maddeler) && veri.maddeler.length === 3) {
                if (maddelerBaslik) maddelerBaslik.classList.remove("d-none");

                veri.maddeler.forEach((madde, index) => {
                    const li = document.createElement("li");
                    li.className = "list-group-item d-flex align-items-start py-3 border-bottom";

                    // Madde numarası rozeti
                    const rozet = document.createElement("span");
                    rozet.className = "badge bg-primary rounded-pill me-3 mt-1";
                    rozet.textContent = (index + 1).toString();

                    // Madde metni (XSS koruması için textContent)
                    const yazi = document.createElement("span");
                    yazi.className = "text-dark fw-medium lh-base";
                    yazi.textContent = madde;

                    li.appendChild(rozet);
                    li.appendChild(yazi);
                    sonucListesi.appendChild(li);
                });

                if (durumRozeti) {
                    durumRozeti.className = "badge bg-success-subtle text-success";
                    durumRozeti.textContent = "Tamamlandı (Paragraf + 3 Madde)";
                }
            } else {
                throw new Error("Model yanıtında beklenen 3 madde formatı bulunamadı.");
            }

        } catch (hata) {
            console.error("Ağ veya istemci hatası:", hata);
            hataGoster("Sunucuya bağlanırken bir ağ hatası oluştu veya istek zaman aşımına uğradı.");
            sonucListesi.replaceChildren();
            const li = document.createElement("li");
            li.className = "list-group-item text-danger py-3 border-0";
            li.textContent = "Bağlantı hatası: Sunucuya ulaşılamadı.";
            sonucListesi.appendChild(li);
        } finally {
            yukleniyorDurumu(false);
        }
    });
});
