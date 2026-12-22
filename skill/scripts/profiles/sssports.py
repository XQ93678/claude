"""SS SPORTS (@SS_SPORTS-f6f): 6-9 short videos a day, Morocco against its rivals: TV rows, stadium trouble, Algeria, the Sahara, Spain, street clips.

Built 21 Dec 2026 from his 258 videos of 15 Nov - 20 Dec. Known limit: about half of his videos play a phone, street or TV clip
that no newspaper wrote about, so the YouTube tab matters as much as the news. Nothing here was blind-tested: trust the exam tab.
"""
import re
import clipwatch

NAME, SHORT = "SS SPORTS", "إس إس"
EARS = False
ID = "UC0fbpY66jBS7d0TmfjiFQFg"


def feeds(gnews):
    F = {n: (u, s) for n, u, s in (
        ("Assahifa", "https://assahifa.com/feed", "MA"), ("Hespress", "https://www.hespress.com/feed", "MA"), ("Al3omk", "https://al3omk.com/feed", "MA"), ("Barlamane", "https://www.barlamane.com/feed/", "MA"),
        ("Akhbarona", "https://www.akhbarona.com/feed/index.rss", "MA"), ("Echorouk", "https://www.echoroukonline.com/feed", "DZ"), ("Ennahar", "https://www.ennaharonline.com/feed/", "DZ"), ("El Bilad", "https://www.elbilad.net/feed", "DZ"))}
    for n, q in {"GN Tebboune": "تبون", "GN Algerian media": "الإعلام الجزائري المغرب", "GN Algerian army": "الجيش الجزائري", "GN Polisario": "البوليساريو", "GN CAF": "الكاف المغرب", "GN World Cup": "نهائي مونديال 2030",
                 "GN national team": "المنتخب المغربي", "GN viral Morocco": "فيديو المغرب يثير الجدل", "GN fans": "جماهير شغب ملعب", "GN Tunisian media": "الإعلام التونسي المغرب", "GN Egyptian media": "الإعلام المصري المغرب"}.items():
        F[n] = (gnews(q, "ar", "MA"), "INT")
    F["GN Spain"] = (gnews("Marruecos", "es", "ES"), "ES")
    F["GN France"] = (gnews("Maroc Algérie", "fr", "FR"), "FR")
    return F


# one plain search each: people and places that come back in his titles
BEATS = ("لقجع", "حفيظ دراجي", "بن شيخ الجزائر", "الركراكي", "حكيمي", "زياش", "الكاف الجزائر", "السنغال المغرب", "الطاس كأس إفريقيا",
         "منتخب تونس", "مولودية الجزائر جماهير", "جماهير الرجاء الوداد", "مرتضى منصور", "حسام حسن", "شجار مباراة لاعبين", "اقتحام ملعب", "حافلة لاعبين رشق", "الجزائر النيجر الجيش", "حفتر الجزائر",
         "تندوف احتجاجات", "المنطقة العازلة", "سبتة", "شيرينغيتو المغرب", "الزليج الجزائر", "مهاجرين أفارقة المغرب", "مغربي اعتداء الخارج", "الدار البيضاء توقيف فيديو", "الحوثي السعودية انفجار")

CLASHES = r"يهاجم|هجوم|يرد|ترد |رد قوي|يهين|إهان|يفضح|تفضح|فضيح|يسخر|سخرية|مسخرة|يقصف|بهدل|شجار|مشادة|اشتباك|شغب|اعتداء|يعتد|تعتدي|اقتحام|تقتحم|انسحاب|تنسحب|غضب|غاضب|سعار|صدمة|يصدم|صادم|احتجاز|توقيف|اعتقال|طرد|يعترف|اعترف|تكسير|رشق|احتجاج|يتهم|تتهم|يهدد|تهديد|خطير|فوضى|ataca|acusa|insult|polémic|polemic|pelea|clash|violen"
MOR = r"المغرب(?! العربي)|مغربي|مغارب|الركراكي|(?<!ال)حكيمي|زياش|لقجع|بونو|دياز|الصحراء|الداخلة|البيضاء|maroc|marruec|marroqu|morocc|lekjaa|hakimi|regragui"
OFFICIAL = r"مجلس الوزراء|قانون.{0,3}المالية|قبل_قليل|اجتماعا|يترأس|عقب استقباله|يستقبل|مجلس قضاء|تشييع|يعزي|منحة|الأجر الوطني|النص الكامل|الندوة الصحفية|ندوة صحفية"
SUBJECT = re.compile(MOR + r"|الجزائر|جزائري|تبون|بوليساريو|تندوف|الكاف\b|ceuta|سبتة|algér|argel", re.I)

SCOUT = {
    "WATCHED": {"SS SPORTS": ID, "Anas Tube": "UCC74MjISiZNJOFzEOnKq7RQ"},
    "FEEDS": feeds, "BEATS": BEATS,
    "YTQ": ["المغرب الجزائر", "الإعلام الجزائري المغرب", "تبون", "الجماهير الجزائرية", "الإعلام التونسي المغرب", "الإعلام المصري المغرب", "الإعلام الإسباني المغرب", "البوليساريو", "المنتخب المغربي", "لقجع", "مونديال 2030 المغرب"],
    "CATS": [
        ("fans / fights", 22, r"جماهير|جمهور|مشجع|شغب|شجار|اقتحام|تقتحم|رشق|التراس|ألتراس|supporters|aficionados|fans"),
        ("Polisario / Sahara", 17, r"بوليساريو|بوليزاريو|تندوف|المنطقة العازلة|مينورسو|الصحراء المغربية|الصحراء الغربية|polisario|sahara|sáhara"),
        ("TV row / media", 24, r"الإعلام|إعلامي|اعلامي|صحفي|صحافي|قناة|مذيع|على المباشر|برنامج|دراجي|الهداف|شيرينغيتو|تشيرينغيتو|chiringuito|journaliste|periodista"),
        ("football", 21, r"كأس|منتخب|الكاف\b|لاعب|مدرب|مباراة|فيفا|مونديال|كرة القدم|لقجع|الركراكي|حكيمي|زياش|mundial|fútbol|fifa|\bcan 20|coupe|football"),
        ("Algeria regime / army", 22, r"الجزائر|جزائري|تبون|شنقريحة|القبايل|القبائل|argelia|algérie|algeria|tebboune"),
        ("Spain / Europe", 15, r"إسبانيا|اسبانيا|إسباني|سبتة|مليلية|فيخو|فرنسا|españa|ceuta|melilla|espagne"),
        ("street clip / crime", 23, r"مهاجر|توقيف|اعتقال|لحظة|مشهد|مشاهد|فيديو|سرقة|السلاح الأبيض"),
        ("Africa / Middle East", 16, r"النيجر|ليبيا|حفتر|موريتانيا|\bمالي\b|السنغال|مصر|السعودية|الحوثي|لبنان|تونس"),
        ("Morocco domestic / economy", 9, r"المغرب|مغربي|المغاربة|marruecos|maroc"),
    ],
    "RIVAL": re.compile(r"الجزائر|جزائري|تبون|بوليساريو|إسباني|اسباني|إسبانيا|السنغال|سنغالي|تونس|مصر|argel|algér|españa|espagne|polisario|sénégal", re.I),
    "RISKY": [(40, "a bare hashtag, no story", r"^\s*#\S+\s*$"), (30, "official news, not his kind of story", OFFICIAL), (12, "match page or result, no row in it", r"بث مباشر|القناة الناقلة|القنوات الناقلة|موعد|التشكيل|يتعادل|نتيجة|حصة تدريبية|تصنيف"),
              (8, "graphic / deaths", r"مقتل|جثة|انتحار|اغتصاب|وفاة|تشييع|muert|mort\b|viol"), (6, "religion", r"القرآن|الكعبة|المسجد|iglesia"), (6, "health of a leader / unproven leak", r"مرض تبون|لا أخلاقي|فيديو مسرب|مخل بالحياء"), (5, "court case", r"المحكمة|محاكمة|قاضي|juicio|tribunal")],
    "STRONG": re.compile(CLASHES, re.I),
    "CLASH": re.compile(CLASHES, re.I),
    "CORE": re.compile(MOR + r"|الجزائر|جزائري|تبون|بوليساريو|بوليزاريو|تندوف|مينورسو|سبتة|لكاف\b|الكاف\b|حفتر|رادس|مرتضى منصور|حسام حسن|دراجي|فيخو|شيرينغيتو|argel|algér|ceuta|polisario|sahara", re.I),
}

PEERS = {
    "الصحيفة": "UC3h8RlG2J1vznswTBY07FLw", "الواقع المُر": "UCNNSHJppPrPAIhFmvCTyC_Q", "TFK SPORTS": "UCzcfr91yBYP10dsTCKyyg3g", "سبورت مونديال": "UCN8sJrduywZdlLhQbPP2L2w", "Anouar Plus": "UCfDB7M-rbkcDdLZ1G_AvVLg",
    "الدبلوماسية الوطنية TV": "UChPz9ltP0dsTknxDEwm12kg", "Simo News": "UC3ZnZ6GtiNTf6QynNAiwnGg", "سفيان بن عيسى": "UC7vaq-Xp0jAYQD7sYCAt2-A", "Hamza Post": "UCUKXayrgMm8_oBF8DnO0bBg", "مدار المغرب": "UCf6vNDqwkWBxddzGQVfRzaw",
    "رشيد بن براهيم": "UCyvl-wbIOCL5RHhdVc57LCg", "الخبر السريع": "UCeCyM2IWF2HDRbOLNH5_Llg", "BOTOLA TV": "UC3hVWVV0z_FwITaqSVsK63A", "تمغربيت 360": "UCcvYj2YdfXkK3PAsxvGQPhw", "يوسف التمسماني": "UCRwblmFYgu06bXH_H_ceIfQ",
    "كيفاش ميديا": "UCmi46e6wEmwCSTiVZhDS6Ow", "وليد كبير": "UCkjUXhhhlqSZUj0F3DAG8sw", "بنالتي سبورت": "UCn_Ia0hppkfRaFkT3-UAm8Q", "Maghrib Vibes": "UCIXOkZ0kcYActIIXPLvS4pA", "أطلس نيوز": "UC81ZyJ3v42rwlc7tB2S0wRA",
}
STATIONS = {"Mosaique FM": ("UC6y8T-vG9SeQ-FKOCt_o8MA", "TN"), "Sport Mosaique": ("UC0tFnCOms-BMn_GW23O_9Rw", "TN"), "Diwan Sport": ("UCrsQZt3wEaxM-WzWo1J6h3w", "TN"), "Elhiwar Sport": ("UCpbWIjml4Jl7JW9HlFG935g", "TN"), "Bayari": ("UCZOOTnA0uHHldfweqCEltYA", "TN"),
            "ONTime Sports": ("UCKDpgAqxLXCt9tJwWaZS8CQ", "EG"), "الكورة مع فايق": ("UCjRue9Al0EBMV4dh17gir-Q", "EG"), "Chiringuito Inside": ("UCznSLkPhcORf0JhonB7Aegg", "ES"), "wiwsport": ("UCHn5YpOue63hcWMtICpYnKA", "SN")}

CLIPWATCH = {
    "CHANNELS": {**{n: c for n, c in clipwatch.CHANNELS.items() if c[1] in ("DZ", "MA")}, **STATIONS, **{n: (c, "PEER") for n, c in PEERS.items()}},
    # public TikTok embed pages, no login. Only clips whose text names one of his subjects are kept
    "SOCIAL": {n: (c, t, "") for n, c, t in (("Mosaique FM", "TN", "mosaiquefm"), ("Diwan Sport", "TN", "diwansport"), ("Ennahar TV", "DZ", "ennhar.tv"), ("Chiringuito Inside", "ES", "elchiringuitotv"), ("watanserb", "?", "watanserb"),
               ("lalgerie.monamour", "DZ", "lalgerie.monamour"), ("kasar521", "?", "kasar521"), ("no_sense007", "?", "no_sense007"), ("kahimoanwar", "?", "kahimoanwar"), ("nacm6269", "?", "nacm6269"))},
    "NAMES_MOROCCO": SUBJECT,
    "CLIP": [
        (32, "كيهضرو على المغرب", MOR + r"|المخزن|المراركة"),
        (28, "تبون والجزائر", r"الجزائر|جزائري|تبون|شنقريحة|النظام الجزائري|الكراغلة|algér|tebboune"),
        (30, "جماهير وشغب", r"جماهير|جمهور|مشجع|شغب|اقتحام|اقتحم|تكسير|رشق|رادس|supporters"),
        (30, "شجار أو إهانة على المباشر", r"شجار|مشادة|يهين|إهان|بهدل|يقصف|يسخر|سخرية|مسخرة|يفضح|على المباشر|بلاطو|ينفجر|يطرد|يغادر"),
        (24, "صحافي أو قناة", r"صحفي|صحافي|إعلامي|اعلامي|الإعلام|الاعلام|محلل|قناة|دراجي|الهداف|شيرينغيتو|chiringuito"),
        (26, "البوليساريو والصحراء", r"بوليساريو|تندوف|المخيمات|المنطقة العازلة|مينورسو|polisario"),
        (24, "إسبانيا", r"إسباني|اسباني|سبتة|مليلية|فيخو|سانشيز|españ|ceuta|feij"),
        (24, "مشهد صادم", r"صادم|لحظة|مشاهد|مشهد|توقيف|اعتقال|اعتداء|خطير|مهاجر|سرقة|انفجار"),
        (18, "الكورة", r"الكاف\b|كأس|منتخب|المنتخب|مونديال|لاعب|مدرب|2028|2030"),
    ],
    "DULL": re.compile(clipwatch.DULL.pattern + "|" + OFFICIAL, re.I),
    "VIRAL": ["الجماهير الجزائرية", "شغب جماهير ملعب", "شجار لاعبين مباراة", "مشادة على المباشر", "تبون المغرب", "الإعلام الجزائري المغرب", "الإعلام التونسي المغرب", "الإعلام المصري المغرب", "الإعلام الإسباني المغرب", "تشيرينغيتو المغرب", "صحفي يرد على تبون",
              "قناة الهداف", "حفيظ دراجي", "الكاف الجزائر المغرب", "لقجع", "مخيمات تندوف", "المنطقة العازلة الجيش المغربي", "الجيش الجزائري النيجر", "مشهد صادم المغرب", "فيديو أثار ضجة المغرب", "الدار البيضاء توقيف", "مغربي في الخارج اعتداء", "مهاجر إفريقي المغرب",
              "زياش حكيمي براهيم دياز", "مونديال 2030 المغرب إسبانيا", "مرتضى منصور حسام حسن"],
}
