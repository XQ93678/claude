"""Global SPO (@GlobalSPO): replays what Tunisian (some Egyptian, Libyan) radio and TV say about Morocco.

Built 20 Dec 2026 from his 109 videos of 20 Oct - 19 Dec. Titles of 14-30 Nov were kept apart for the test.
The stations almost never write "Morocco" in a title: the part he takes is a few minutes inside a talk about tourism, stadiums, factories...
So station uploads are rated by SUBJECT, and ears.py listens to the best ones.
"""
import re

NAME, SHORT = "Global SPO", "غلوبال"
EARS = True


def feeds(gnews):
    F = {n: (u, "MA") for n, u in {
        "Hespress": "https://www.hespress.com/feed", "Assahifa": "https://assahifa.com/feed", "Al3omk": "https://al3omk.com/feed", "Yabiladi": "https://www.yabiladi.com/rss/news.xml",
        "Medias24": "https://www.medias24.com/feed", "Barlamane": "https://www.barlamane.com/feed/", "Akhbarona": "https://www.akhbarona.com/feed/index.rss"}.items()}
    for n, q in {"GN national team": "المنتخب المغربي", "GN King": "الملك محمد السادس", "GN World Cup": "المغرب مونديال 2030", "GN tourism": "السياحة المغرب", "GN Tunisia": "تونس المغرب",
                 "GN industry": "الصناعة المغربية", "GN first in Africa": "المغرب الأول إفريقيا"}.items():
        F[n] = (gnews(q, "ar", "MA"), "INT")
    F["GN France"] = (gnews("Maroc Tunisie", "fr", "FR"), "FR")
    F["GN Afrique"] = (gnews("Maroc classement Afrique", "fr", "MA"), "FR")
    return F


BEATS = ("لقجع", "حسين جنيح", "نهائي مونديال 2030", "وليد الركراكي", "أشرف حكيمي", "جوائز الكاف", "الكاف المغرب", "نهائي كأس إفريقيا السنغال المغرب", "كأس إفريقيا 2028", "ملاعب المغرب", "تصنيف الفيفا المغرب", "المنتخب المغربي لأقل من", "كرة القدم النسوية المغرب",
         "مراكش سياحة", "مهرجان مراكش", "فاس", "فنادق المغرب", "القفطان المغربي", "الزليج المغربي", "اليونسكو المغرب", "الكسكس المغربي", "الراب المغربي", "الأغنية المغربية",
         "استثمار المغرب مصنع", "صناعة السيارات المغرب", "ميناء طنجة المتوسط", "الفوسفاط المغرب", "الخطوط الملكية المغربية", "القطار فائق السرعة المغرب", "زيت الزيتون المغرب", "تمور المغرب", "الأضاحي المغرب", "السكن المغرب دعم", "الصحراء المغربية مجلس الأمن",
         "الصناعة العسكرية المغرب", "منتخب تونس", "السياحة تونس")

WORDS = [   # (points, label, pattern): what a station talks about when he takes the clip
    (45, "كيهضرو على المغرب", r"(?<!النادي )المغرب(?! العربي| الكبير| الفاسي)|مغربي|مغاربة|المغاربة|مراكش|الرباط|طنجة|لقجع|الركراكي|(?<!ال)حكيمي|بوعدي|محمد السادس|\bmaroc|marocain|marrakech|lekjaa|regragui|hakimi|morocc|marruec|marroqu|سبتة|ceuta"),
    (28, "السياحة والفنادق", r"سياح|سياحة|السياح|فنادق|نزل\b|وكالات الأسفار|touris|hôtel"),
    (28, "الاستثمار والصناعة", r"استثمار|مستثمر|مصنع|صناعة|تصنيع|سيارات|تصدير|صادرات|ميناء|موانئ|بورصة|مناخ الأعمال|invest|industri|export|\bport\b"),
    (28, "الفوسفاط والطاقة", r"فسفاط|فوسفاط|الطاقات المتجددة|الهيدروجين|phosphate"),
    (26, "الملاعب والبنية التحتية", r"ملعب|ملاعب|البنية التحتية|القطار|السكك|مطار|الخطوط التونسية|طريق سيارة|stade|tunisair|aéroport|infrastruc"),
    (26, "التراث والأكل واللباس", r"تراث|يونسكو|قفطان|زليج|كسكس|كسكسي|لباس تقليدي|حرف|صناعات تقليدية|patrimoine|unesco"),
    (26, "الفلاحة والأضاحي", r"أضاحي|الأضحى|علوش|أغنام|زيت الزيتون|زيتون|تمور|الفلاحة|مواشي|سردين|الصيد البحري"),
    (24, "الكورة: الكاف والمنتخبات", r"الكاف|المنتخب|منتخب|كان 20|كأس إفريقيا|كأس العالم|مونديال|تكوين الشبان|مراكز التكوين|الجامعة التونسية|جنيح|\bcaf\b|coupe du monde"),
    (24, "تونس وإفريقيا والمنافسة", r"إفريقي|افريقي|منافسة (?!قوية)|الأسواق|أفضل \d+|الأولى عالمي|المرتبة"),
    (22, "السكن والقدرة الشرائية", r"السكن|الكراء|القدرة الشرائية|الأجور|الزواج|الأسعار|logement"),
    (22, "الفن والمهرجانات", r"مهرجان|راب|أغنية|الفنان|سينما|festival"),
    (20, "الدبلوماسية", r"الصحراء الغربية|المغاربي|الساحل|السعودية|الخليج|ترامب|دبلوماسي"),
    (24, "برنامج حواري كيسمعو", r"extra ?time|البرهان|o.star|midi ?mag|midi ?express|ميدي|récap sport|samedi sport|dimanche sport|سبور ماكس|t.?foot|الدوامة|التاسعة سبور|l.émission 2\.0|إيكو|eco ?mag|sport xtra|رونديفو|politica|بوليتيكا"),
    (14, "مقارنة أو انتقاد", r"لماذا|علاش|مقارنة|تراجع|فشل|أزمة|متأخر|الفرق بين|مقارنة ب|يوجع|كارثة|pourquoi|classement|performant"),
]
DULL = re.compile(r"نقل مباشر|أهداف|ملخص|نشرة(?! اليوم$)|الطقس|النشرة الجوية|وصفة|بنة على|(?<!\w)(?:ال)?شاف\b|الحظ|موجز|كاميرا|épisode|التسخينات|highlights|مسلسل|الحلقة \d|برومو|promo", re.I)

TN = {"Radio Med": "UCEooKC0d3FHHsBpM5sMTjOg", "Diwan FM": "UCOvTt3b378hpuUXgb46UdMQ", "Diwan Sport": "UCrsQZt3wEaxM-WzWo1J6h3w", "Mosaique FM": "UC6y8T-vG9SeQ-FKOCt_o8MA", "Sport Mosaique": "UC0tFnCOms-BMn_GW23O_9Rw",
      "IFM": "UCvPW0VhnTcxYjWIxCvMlw2Q", "Express FM": "UCsaqqAo0mZZIgdPjydZixMg", "Attessia TV": "UCQS3ejF2jBAhwmbGD9Q3oeA", "Watania Sports": "UCbrhBqzT4BmwmkzSdaLsxYA", "Jawhara FM": "UCXowBzuwUrjfRt68d5VphAg",
      "Elhiwar Ettounsi": "UCXzmMkXaHxMVlutDBD8goHA", "Elhiwar Sport": "UCpbWIjml4Jl7JW9HlFG935g", "Bayari": "UCZOOTnA0uHHldfweqCEltYA"}
EG = {"ON Sport": "UCo2TvjBHS1BtyIkeGGTMe6w", "ONTime Sports": "UCKDpgAqxLXCt9tJwWaZS8CQ", "ONsport FM": "UCjkjZmwPrUPQR92jUECr13Q", "الكورة مع فايق": "UCjRue9Al0EBMV4dh17gir-Q", "MBC Masr 2": "UCnqKM1KHxBoSiKTekOBBamA",
      "شوبير": "UC-7KIMfFLZ5gEafVZ_3HuUg", "الناظر مع شوبير": "UCgqUlr44CfUGG8KL6P6tWjA"}

# People and small outlets we follow (the user, 20 Dec 2026: no Al Jazeera, DW, France 24 or other giants, nothing Moroccan).
# Numbers: videos naming Morocco in the last 30 days / all their videos (14 days where marked). Only those videos are shown.
ABROAD = {
    "أنور مالك": ("UCYdLYrneJ2YAwbt3ZewllVw", "DZ"),          # journalist, 14/52
    "هشام عبود": ("UCVWgZtP5u1r3ehLWz1anVZg", "DZ"),          # journalist, 2/10
    "عبدو سمار": ("UCfyGblFEaJ8jtgc3YdzSJLw", "DZ"),          # journalist, 5/87
    "محمد العربي زيتوت": ("UC0tK7FbLRl4jNbTswoSVDEw", "DZ"),  # opponent, 10/120
    "كورة كاش (محمد أبوزيد)": ("UCZI4i5DCeIPZiod2mMcVMeQ", "EG"),   # 14/17, median 73K views
    "المدرب الخام": ("UCzHkbK3pO6LoKJ48khL2aYQ", "EG"),       # 69/106
    "Ahmed Sharkawy": ("UCguQeIOsj9Pqt1h2B24nhrw", "EG"),     # 5/6 in 14 days, median 65K
    "احمد الاهلاوي": ("UCz84eHwjnQAXha6wBhCRbbQ", "EG"),      # 9/16 in 14 days
    "أسعد الشرعي": ("UCC1qEjmFQa_7I_9qJ2HoNmg", "YE"),        # mostly Shorts
    "رضا ملحم": ("UCcs6j-tYFyagQYwOcdpPpsw", "JO"),           # 1/4 in 14 days
    "قناة الحوار": ("UC_fNP2ettM5ius4BZ6G7MOg", "GB"),        # 5/111, median 95K
    "Chiringuito Inside": ("UCznSLkPhcORf0JhonB7Aegg", "ES"),       # 2/58 in 14 days, median 100K
    "Cosas Militares": ("UCnFpsQzFgkbd6xY-WL9Xu1g", "ES"),    # 7/23 in 14 days
    "El Peso de España": ("UC7xJrDNim7tQt3bqBhSLUwg", "ES"),  # 7/13 in 14 days
    "Radio Libertad": ("UCbYu128-_tCzaArNr5R2DIw", "ES"),     # 15/120
    "Miguel Ángel Pérez": ("UCjuWGQNlzBp9RDuOIMRTeeA", "ES"), # journalist, 6/46
    "Iker Jiménez": ("UCS5gWLAaKdiLQb0m_FGxCDg", "ES"),       # 4/56
    "José David López": ("UCjZ3aFKADxjldgk1jo_oOuw", "ES"),   # journalist, 2/29
    "Les News de Samir": ("UC98ROHJqkYFL0DK-BRqXDsQ", "FR"),  # 6/69
    "DME En Direct": ("UCbEy0LafOIvzAKyFz3AYaaw", "FR"),      # 2/120, median 40K
    "After Foot": ("UCUdwSuEopnWNpibR9-dgciw", "FR"),         # 3/120, median 43K
    "wiwsport": ("UCHn5YpOue63hcWMtICpYnKA", "SN"),           # 3/25
}
BUSY = ("Radio Libertad", "After Foot")
# TikTok and Instagram accounts, each one linked from the person's own YouTube page: {name: (country, tiktok, instagram)}
SOCIAL = {
    "أنور مالك": ("DZ", "", "anwarmalek"), "أسعد الشرعي": ("YE", "assad_alshareey", ""), "Ahmed Sharkawy": ("EG", "", "ahmedcherkaoui2026"),
    "Chiringuito Inside": ("ES", "elchiringuitotv", "elchiringuitotv"), "Radio Libertad": ("ES", "radiolibertad_", "radiolibertad107"), "Miguel Ángel Pérez": ("ES", "medidascautelaresmap", "medidascautelares"),
    "Iker Jiménez": ("ES", "navedelmisterio", "navedelmisterio_"), "José David López": ("ES", "elenganche1010", "josedavidlopez10"), "DME En Direct": ("FR", "", "dme_en_direct"), "wiwsport": ("SN", "", "wiwsport"),
    "Diwan FM": ("TN", "diwanfm", "diwanfm"), "Diwan Sport": ("TN", "diwansport", "diwansport"), "Mosaique FM": ("TN", "mosaiquefm", "mosaiquefm"), "IFM": ("TN", "", "radioifm"), "Express FM": ("TN", "", "express.fm"),
    "Jawhara FM": ("TN", "jawharafm", "jawharafm"), "Nessma": ("TN", "", "nessmatv"), "إبراهيم فايق": ("EG", "", "ibrahimfayek"), "Partidazo COPE": ("ES", "", "partidazocope"),
    "Elhiwar Ettounsi": ("TN", "tvelhiwarettounsi", "elhiwarettounsi.tv"),
}
NAMES_MOROCCO = re.compile(r"(?<!النادي )المغرب(?! العربي| الكبير| الفاسي)|مغربي|مغربية|مغاربة|محمد السادس|لقجع|الركراكي|(?<!ال)حكيمي|سبتة|مليلية|maroc|morocc|marruec|marroqu|ceuta|melilla|lekjaa|regragui|hakimi", re.I)

SCOUT = {
    "WATCHED": {"Global SPO": "UC7w9GnzruI9Q2SsnALWBFnw"},
    "FEEDS": feeds, "BEATS": BEATS,
    "YTQ": ["الإعلام التونسي المغرب", "تونس المغرب", "المنتخب المغربي", "لقجع", "مراكش", "الإعلام المصري المغرب", "ملاعب المغرب", "السياحة المغرب"],
    "CATS": [
        ("world cup / CAF", 22, r"كأس|منتخب|الكاف\b|لاعب|مدرب|فيفا|مونديال|كرة القدم|لقجع|الركراكي|حكيمي|football|\bcan 20|coupe"),
        ("tourism", 25, r"سياح|فنادق|مراكش|touris|hôtel"),
        ("heritage", 24, r"زليج|يونسكو|يونيسكو|قفطان|تراث|كسكس|unesco|caftan"),
        ("industry / investment", 23, r"استثمار|مصنع|صناع|سيارات|ميناء|فوسفاط|صادرات|تصدير|invest|industri|export|phosphate|usine|port "),
        ("infrastructure", 22, r"ملعب|ملاعب|قطار|مطار|طيران|الخطوط الملكية|طرق سيار|stade|tgv|aéroport"),
        ("farming / food", 20, r"زيتون|تمور|أضاح|أغنام|مواشي|قطيع|فلاح|سردين|agric|olive"),
        ("art / festivals", 19, r"مهرجان|راب|أغنية|فنان|سينما|festival"),
        ("King / palace", 22, r"الملك محمد|جلالة الملك|ولي العهد|مولاي الحسن|mohammed vi"),
        ("Sahara / diplomacy", 14, r"الصحراء|مجلس الأمن|بوريطة|سفير|sahara"),
        ("daily life", 16, r"السكن|الأجور|القدرة الشرائية|الزواج|الأسعار|logement"),
        ("Morocco domestic / economy", 10, r"المغرب|مغربي|المغاربة|maroc"),
    ],
    "RIVAL": re.compile(r"تونس|التونسي|مصر|ليبيا|السنغال|الجزائر|tunisi|égypte|afrique|إفريقيا|افريقيا", re.I),
    "STRONG": re.compile(r"الأول|أول|يتصدر|تتصدر|يكتسح|قياسي|تاريخي|عالمي|يتفوق|تتويج|يتوج|أفضل|ملايين|مليار|record|premier|leader|1er|classement|يعلن|تعيين", re.I),
    "CORE": re.compile(r"المغرب(?! العربي)|مغربي|المغاربة|مراكش|الرباط|طنجة|الدار البيضاء|فاس\b|لقجع|الركراكي|حكيمي|القرويين|محمد السادس|maroc|marrakech|lekjaa|regragui|hakimi", re.I),
    "CLASH": re.compile(r"الأول|يتصدر|يكتسح|قياسي|تاريخي|يتفوق|تتويج|أفضل|أكبر|يعيد|تعيين|يطلق|تدشين|افتتاح|اتفاقية|record|premier|leader|classement", re.I),
}
CLIPWATCH = {
    "CHANNELS": {**{n: (c, "TN") for n, c in TN.items()}, **{n: (c, "EG") for n, c in EG.items()}, **ABROAD}, "ABROAD": ABROAD, "BUSY": BUSY, "SOCIAL": SOCIAL, "NAMES_MOROCCO": NAMES_MOROCCO, "READ_TEXT": True, "KINDS": ("UULF", "UUSH", "UULV"),
    "CLIP": WORDS, "DULL": DULL,
    "VIRAL": ["الإعلام التونسي المغرب", "محلل تونسي المغرب", "تونسي المغرب", "إعلامي تونسي لقجع", "إذاعة تونسية المغرب", "راديو تونس المغرب", "خبير تونسي المغرب", "تونس المغرب مقارنة", "السياحة تونس المغرب", "الإعلام الليبي المغرب",
              "ليبي المغرب", "الإعلام المصري المغرب", "محلل مصري المغرب", "بودكاست تونس المغرب", "ملاعب المغرب تونس", "Tunisie Maroc", "القفطان تونس المغرب", "الركراكي الإعلام التونسي", "حكيمي الإعلام العربي", "الإعلام العربي المغرب"],
}
