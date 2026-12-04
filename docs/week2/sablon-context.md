# Şablonların view'dan beklediği değişkenler (front end ↔ back end anlaşması)

Şablonlar: `core/templates/base.html`, `core/templates/core/{index,profil,eslesmeler,firma,ogretmen,tesekkurler}.html`

> **Week 4 güncellemesi (firma geri bildirimi):** İlan formu eklendi (`firma.html`), ilana *alan / bölüm*, *çalışma saatleri* ve
> *beklenen deneyim düzeyi* geldi, profil ve ilan formuna **Elektrik** alanı eklendi. Yeni/değişen yerler **(yeni)** ile işaretli.
> Modelde yapılması gerekenler en alttaki **7. bölümde**.
>
> **Week 4 arka uç (Yusuf):** 7. bölümdeki öneri uygulandı (migration `0003`). `firma` ve `firma_tesekkur` URL'leri,
> öğretmen paneli filtreleri (`alan`, `okul`) eklendi. Ön yüzden istenen küçük şablon değişiklikleri **8. bölümde**.
Stil: `core/static/core/style.css`

## 1. URL adları (`{% url %}` bunları arar)

Şablonlar bu adları kullanıyor. Biri eksikse sayfa `NoReverseMatch` hatası verir.

| Ad           | Önerilen yol     | Şablon                    |
|--------------|------------------|---------------------------|
| `index`      | `/`              | `core/index.html`         |
| `profil`     | `/profil/`       | `core/profil.html`        |
| `eslesmeler` | `/eslesmeler/`   | `core/eslesmeler.html`    |
| `ogretmen`   | `/ogretmen/`     | `core/ogretmen.html`      |
| `firma` **(yeni)** | `/firma/`  | `core/firma.html`         |
| `firma_tesekkur` **(yeni)** | `/firma/tesekkurler/` | `core/tesekkurler.html` |

`config/urls.py` (uygulandı):

```python
from core import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", views.index, name="index"),
    path("profil/", views.profil, name="profil"),
    path("eslesmeler/", views.eslesmeler, name="eslesmeler"),
    path("ogretmen/", views.ogretmen, name="ogretmen"),
    path("firma/", views.firma, name="firma"),
    path("firma/tesekkurler/", views.firma_tesekkur, name="firma_tesekkur"),
]
```

Not: `firma` ve `ogretmen` URL'leri artık var. `core/index.html` içindeki "Öğretmenim" ve "Firmayım" butonları
`{% url 'ogretmen' %}` ve `{% url 'firma' %}` yapılabilir (8. bölüm).

Namespace (`app_name = "core"`) eklenirse şablonlarda `{% url 'core:profil' %}` gibi değişmesi gerekir; haber verin.

## 2. `index` → `core/index.html`

Context değişkeni yok.

## 3. `profil` → `core/profil.html`

| Değişken    | Tür                                | Şablonda kullanılan alanlar |
|-------------|------------------------------------|-----------------------------|
| `beceriler` | `Skill` queryset'i (ya da listesi) | `id`, `name_tr`             |

Boşsa şablon "Beceri listesi henüz yüklenmedi." yazar.

## 4. Profil formunun gönderdiği GET parametreleri

Form `GET` ile `{% url 'eslesmeler' %}` adresine gider, örneğin:
`/eslesmeler/?alan=machining&beceri=1&beceri=5&beceri=6`

| Parametre | Değer                                                   | Okuma                          |
|-----------|---------------------------------------------------------|--------------------------------|
| `alan`    | `machining` / `welding` / `automation` / `electrical` **(yeni)** / `other` (`StudentProfile.Field` ile aynı) | `request.GET.get("alan")`      |
| `beceri`  | `Skill.id`, birden çok kez gelebilir                     | `request.GET.getlist("beceri")`|

Bu değerler kullanıcıdan geliyor: sayı olmayan id'ler ve olmayan alan değerleri view'da elenmeli.

## 5. `eslesmeler` → `core/eslesmeler.html`

| Değişken   | Tür                                               |
|------------|---------------------------------------------------|
| `sonuclar` | `MatchResult` listesi, **en yüksek skor başta**   |

Şablon her `sonuc` için şu alanları okur. Bunlar `core/matching.py` içindeki `MatchResult` ile birebir aynı, yani `match_profile(...)` çıktısı doğrudan verilebilir:

| Alan                         | Tür            | Şablonda ne için                                  |
|------------------------------|----------------|---------------------------------------------------|
| `sonuc.listing.firm.name`    | str            | Kart başlığı                                      |
| `sonuc.listing.type`         | str            | `internship` → Staj, `entry_level_job` → İş, `visit` → Firma ziyareti |
| `sonuc.listing.is_sample`    | bool           | Karttaki sarı "Sample data" etiketi               |
| `sonuc.listing.working_hours` **(yeni)** | str, boş olabilir | Türün yanında küçük gri yazı, ör. "Hafta içi 08:00–17:00". Boşsa gösterilmez |
| `sonuc.listing.experience_level` **(yeni)** | str | `none` → Deneyim gerekmez, `internship_or_workshop` → Staj veya okul atölyesi deneyimi yeterli, `six_months` → En az 6 ay iş deneyimi |
| `sonuc.listing.skills.all`   | Skill'ler      | "(3/4)" içindeki 4 (toplam istenen beceri)        |
| `sonuc.score`                | float, 0.0–1.0 | "Skor 0.75" ve ilerleme çubuğu                    |
| `sonuc.matched`              | Skill listesi  | Yeşil ✓ satırı (`name_tr`)                        |
| `sonuc.missing`              | Skill listesi  | Kırmızı ✗ satırı (`name_tr`)                      |

- `listing.skills.all` için `visible_listings()` içindeki `prefetch_related("skills")` sayesinde ek sorgu atılmaz.
- `sonuclar` boş liste ise şablon "ilan yok" mesajını ve profile dönüş butonunu gösterir.
- Sıralamayı şablon yapmaz; listeyi geldiği sırayla basar.
- Yeni alanlar `Listing` üzerinde olduğu için `select_related`/`prefetch_related` değişikliği gerekmez.
- Alanlar modele eklenmeden de şablon çalışır: Django şablonu olmayan bir alanı hata vermeden boş sayar, satır görünmez.

## 5b. `firma` → `core/firma.html` **(yeni)**

### GET: formu göster

| Değişken    | Tür                                | Şablonda kullanılan alanlar |
|-------------|------------------------------------|-----------------------------|
| `beceriler` | `Skill` queryset'i (ya da listesi) | `id`, `name_tr`             |

Profil sayfasıyla aynı değişken. Boşsa "Beceri listesi henüz yüklenmedi." yazar.
Alan, ilan türü ve deneyim seçenekleri şablona sabit yazıldı (Türkçe etiket + modeldeki İngilizce değer), view'dan gelmiyor.

### POST: formun gönderdiği alanlar

Form `POST` ile `{% url 'firma' %}` adresine gider, `{% csrf_token %}` içerir. Gönderilen alan adları, 7. bölümde önerilen model alanlarıyla **birebir aynı**:

| Form `name`        | Örnek değer | Nereye yazılır | Okuma |
|--------------------|-------------|----------------|-------|
| `firm_name`        | `Firma A` (en fazla 160, zorunlu) | `Firm.name` | `request.POST.get("firm_name")` |
| `field_of_study`   | `machining` / `welding` / `automation` / `electrical` / `other` (zorunlu) | `Listing.field_of_study` | `request.POST.get("field_of_study")` |
| `type`             | `internship` / `entry_level_job` / `visit` | `Listing.type` (zaten var) | `request.POST.get("type")` |
| `working_hours`    | `Hafta içi 08:00–17:00` (en fazla 60, boş olabilir) | `Listing.working_hours` | `request.POST.get("working_hours", "").strip()` |
| `experience_level` | `none` / `internship_or_workshop` / `six_months` | `Listing.experience_level` | `request.POST.get("experience_level")` |
| `skills`           | `Skill.id`, birden çok kez gelebilir | `ListingSkill` satırları | `request.POST.getlist("skills")` |

- `required` ve `maxlength` sadece tarayıcıda kontrol edilir, atlatılabilir. Aynı kontroller view'da (ya da bir Django `Form`/`ModelForm` ile) tekrar yapılmalı.
- Bilinmeyen seçenek değerleri ve sayı olmayan beceri id'leri elenmeli.
- Form serbest metin olarak sadece `firm_name` ve `working_hours` alıyor. Kişisel veri alanı yok.

### Arka uçta ne oluyor (uygulandı)

- Doğrulama `core/forms.py` → `ListingForm` (ModelForm). `skills` en az bir tane olmalı.
- **Geçerli** → yeni bir `Firm` (`data_source=real`, `publish_consent=False`) + `Listing` + `ListingSkill` satırları,
  `302` ile `{% url 'firma_tesekkur' %}` sayfasına yönlendirme (POST/redirect/GET).
  Başlık otomatik: `"<tür> - <bölüm>"`, ör. `"Staj - Talaşlı imalat"`.
- **Geçersiz** → aynı şablon `400` ile tekrar gösterilir. Context'te `form` var: `form.errors`, `form.non_field_errors`,
  alan bazında `form.firm_name.errors`, `form.skills.errors` vb. (mesajlar Türkçe). Şablon şu an bunları göstermiyor (8. bölüm).
- Aynı ad onaylı bir firmaya ait olsa bile **her gönderimde yeni firma** açılır; böylece kimse başka firmanın adını yazarak
  onaysız ilan yayınlayamaz. Admin onayı: `Firm.publish_consent` işaretlenir (admin'de ilan listesinde toplu işlem de var).
- Onaylanana kadar ilan **ne eşleşmede ne öğretmen panelinde** görünür (`matching.visible_listing_q()`).

## 5c. `ogretmen` → `core/ogretmen.html` **(yeni filtreler)**

GET parametreleri (ikisi de isteğe bağlı, geçersiz değerler sessizce yok sayılır):

| Parametre | Değer | Etki |
|-----------|-------|------|
| `alan`    | `machining` / `welding` / `automation` / `electrical` / `other` | Sadece bu bölümdeki ilanlar sayılır |
| `okul`    | `School.id` | "Okulda öğretiliyor mu?" bu okula göre. Yoksa / geçersizse ilk okul |

Context:

| Değişken | Tür | Not |
|----------|-----|-----|
| `panel.rows` | `DemandRow` listesi, **en çok ilan isteyen beceri başta** | |
| `satir.skill` | `Skill` | `name_tr` |
| `satir.listing_count` **(yeni)** | int | Bu beceriyi isteyen aktif ve onaylı ilan sayısı (sıralama buna göre) |
| `satir.firm_count` | int | Bu ilanların kaç farklı firmadan geldiği |
| `satir.taught` | `True` / `False` / `None` | Evet / Hayır / henüz incelenmedi (`SchoolSkill`) |
| `panel.firm_count` | int | İlanları sayılan farklı firma sayısı |
| `panel.school` | `School` ya da `None` | Karşılaştırılan okul |
| `panel.schools` **(yeni)** | `School` listesi | Okul seçimi için (aynı veri türünden okullar) |
| `panel.gap_count` | int | `taught is False` olan satır sayısı |
| `panel.is_sample` | bool | Gerçek onaylı ilan yoksa örnek veri gösterilir, etiket zorunlu |
| `panel.field_of_study` / `alan` **(yeni)** | str | Seçili bölüm, `""` = hepsi |
| `alanlar` **(yeni)** | `(değer, Türkçe ad)` listesi | Bölüm filtresi için açılır liste seçenekleri |

Örnek veri, sadece hiç gerçek onaylı ilan yokken gösterilir. Gerçek veri varken bir bölümde ilan yoksa liste boş kalır
(örnek veriye geçilmez).

## 6. İlk view taslağı (eski öneri, artık `core/views.py`'de uygulandı)

```python
from django.shortcuts import redirect, render
from .models import Skill

def index(request):
    return render(request, "core/index.html")

def profil(request):
    return render(request, "core/profil.html", {"beceriler": Skill.objects.all()})

def eslesmeler(request):
    beceri_idleri = [i for i in request.GET.getlist("beceri") if i.isdigit()]
    sonuclar = ...  # match_profile(...) ya da match_score ile aynı MatchResult listesi
    return render(request, "core/eslesmeler.html", {"sonuclar": sonuclar})

def firma(request):
    if request.method == "POST":
        ...  # 5b'deki alanları oku, doğrula, Firm + Listing + ListingSkill oluştur
        return redirect(...)  # kayıttan sonra yönlendir (yenilemede çift kayıt olmasın)
    return render(request, "core/firma.html", {"beceriler": Skill.objects.all()})
```

Açık soru: `match_profile()` kaydedilmiş bir `StudentProfile` istiyor. Her GET isteğinde
veritabanına profil yazılsın mı, yoksa eşleştirme kayıt açmadan mı yapılsın? Karar back end'in.

## 7. Modele eklenen alanlar **(uygulandı, migration `0003_listing_field_hours_experience`)**

Firmalardan gelen geri bildirim:
- Firm A: "Çalışma saatleri ve adaylardan beklenen deneyim düzeyi eklenebilir."
- Firm D: "Önce bölümün olması ... daha uygun olur."

İsimler `models.py`'deki mevcut adlandırmaya göre seçildi. Örneğin bölüm alanı için `field` yerine `field_of_study`
öneriyorum, çünkü `StudentProfile` aynı bilgi için zaten `field_of_study` kullanıyor. İki taraf aynı isim ve aynı
seçeneklerle tutulursa ileride "ilanın bölümü = öğrencinin bölümü" karşılaştırması tek satır olur.

### 7.1 Ortak bölüm listesi (`StudentProfile.Field` dışarı alınır, `electrical` eklenir)

```python
class FieldOfStudy(models.TextChoices):
    MACHINING = "machining", "Talaşlı imalat"
    WELDING = "welding", "Kaynak"
    AUTOMATION = "automation", "Endüstriyel otomasyon"
    ELECTRICAL = "electrical", "Elektrik"   # yeni (Firm D: elektrik)
    OTHER = "other", "Diğer"
```

Etiketler, `Listing.Type`'ta yaptığın gibi Türkçe (değerler İngilizce kalıyor). Böylece `get_..._display()` sitede doğrudan kullanılabilir.

`StudentProfile.field_of_study` → `choices=FieldOfStudy.choices` (değerler aynı kalır, sadece `electrical` eklenir).
Not: `views.VALID_ALAN` bu listeden okunduğu için, `electrical` modele eklenene kadar profilde "Elektrik" seçilirse
`eslesmeler` view'ı `alan`'ı boş sayar (hata yok, eşleştirme becerilerle çalışmaya devam eder).
İstersen `StudentProfile.Field = FieldOfStudy` diye eski adı koruyabilirsin, mevcut kod bozulmaz.

### 7.2 `Listing`'e eklenecek alanlar

| Alan | Tür | Seçenekler (değer → şablondaki Türkçe) | Varsayılan |
|---|---|---|---|
| `field_of_study` | `CharField(max_length=20, choices=FieldOfStudy.choices)` | `machining` → Talaşlı imalat, `welding` → Kaynak, `automation` → Endüstriyel otomasyon, `electrical` → Elektrik, `other` → Diğer | `FieldOfStudy.OTHER` |
| `working_hours` | `CharField(max_length=60, blank=True)` | serbest kısa metin | `""` |
| `experience_level` | `CharField(max_length=30, choices=ExperienceLevel.choices)` | `none` → Deneyim gerekmez, `internship_or_workshop` → Staj veya okul atölyesi deneyimi yeterli, `six_months` → En az 6 ay iş deneyimi | `ExperienceLevel.NONE` |

```python
class Listing(SourceModel):
    class Type(models.TextChoices):
        ...  # değişmiyor

    class ExperienceLevel(models.TextChoices):
        NONE = "none", "Deneyim gerekmez"
        INTERNSHIP_OR_WORKSHOP = "internship_or_workshop", "Staj veya okul atölyesi deneyimi yeterli"
        SIX_MONTHS = "six_months", "En az 6 ay iş deneyimi"

    # ... mevcut alanlar ...
    field_of_study = models.CharField(max_length=20, choices=FieldOfStudy.choices, default=FieldOfStudy.OTHER)
    working_hours = models.CharField(max_length=60, blank=True, help_text="e.g. 'Hafta içi 08:00–17:00'")
    experience_level = models.CharField(
        max_length=30, choices=ExperienceLevel.choices, default=ExperienceLevel.NONE
    )
```

Hepsinin varsayılanı olduğu için mevcut satırlar migration'da sorun çıkarmaz: `python manage.py makemigrations core`.

### 7.3 Açık sorular → kararlar

- `Listing.title`: otomatik, `"Staj - Talaşlı imalat"` gibi.
- Firma: her gönderimde yeni `Firm` (onaysız). Admin gerekirse ilanı var olan firmaya taşır.
- Formdan gelen ilan `data_source=real`, `publish_consent=False`: admin onayına kadar görünmez.
- Beceri listesinin bölüme göre filtrelenmesi (Firm D'nin "bölümün yeterlilik kıstasları" önerisi) şimdilik yok. Ön yüzde sadece not var: "Bu bölüm için gereken becerileri aşağıdan seçin." İleride `Skill.category` ile `FieldOfStudy` eşlenerek view'da filtrelenebilir.
- `load_sample_data` örnek ilanlara bölüm, saat ve deneyim ekliyor (eski örnek ilanları da güncelliyor).

## 8. Ön yüzden istenen şablon değişiklikleri **(week 4 arka uç)**

Arka uç bu şablonlara dokunmadı (tek istisna: yeni `tesekkurler.html`). Şunlar ön yüz tarafında yapılmalı:

1. **`firma.html` – hata mesajları.** Geçersiz gönderimde sayfa `400` ile tekrar açılıyor ama hiçbir mesaj görünmüyor ve
   seçimler kayboluyor. Öneri: her alanın altında `{% if form.firm_name.errors %}<p class="form-hata">{{ form.firm_name.errors.0 }}</p>{% endif %}`
   (diğerleri: `field_of_study`, `type`, `working_hours`, `experience_level`, `skills`) ve değerleri geri doldurmak için
   `value="{{ form.firm_name.value|default:'' }}"`, seçili seçenekte `{% if form.field_of_study.value == "machining" %}selected{% endif %}`.
   En sık görülecek hata: hiç beceri seçilmemesi ("En az bir beceri seçin.").
2. **`ogretmen.html` – sayım metni.** Sıralama artık ilan sayısına göre. `{{ satir.firm_count }} firma istiyor` yerine
   `{{ satir.listing_count }} ilan ({{ satir.firm_count }} firma)` gibi bir metin ve alttaki "Sıralama ... farklı firma sayısına göredir"
   notunun "aktif ilan sayısına göredir" olarak güncellenmesi gerekiyor. Şu an sayfa doğru sayıyı (firma) gösteriyor ama not sıralamayı yanlış anlatıyor.
3. **`ogretmen.html` – filtre formu.** `<form method="get">` içinde `alan` açılır listesi (`alanlar` ile döngü, seçili olan `alan`)
   ve `okul` listesi (`panel.schools`, seçili olan `panel.school.id`). Filtre şablonsuz da çalışıyor: `/ogretmen/?alan=welding`.
4. **`index.html` – butonlar.** "Öğretmenim" → `{% url 'ogretmen' %}`, "Firmayım" → `{% url 'firma' %}`.
5. **`tesekkurler.html`** arka uç tarafından en sade hâliyle eklendi; metin ve görünüm ön yüzün kararı.
