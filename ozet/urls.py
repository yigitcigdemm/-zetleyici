from django.urls import path
from . import views

urlpatterns = [
    # Ana kullanıcı arayüzü
    path("", views.index, name="index"),
    # Metin özetleme API uç noktası (PDF Slayt 6 & Slayt 9 ile tam uyumlu)
    path("api/ozet/", views.ozet, name="api_ozet"),
]
