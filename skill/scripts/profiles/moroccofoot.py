"""Morocco Foot (the user's new channel, 22 Dec 2026): what Arabs and other foreigners say about Moroccan football:
the national teams, Moroccan players, the stadiums, the 2030 World Cup. The clips tab matters more than the news.

Sources were found by searching a month of YouTube for Moroccan-football videos and keeping non-Moroccan channels.
No videos of the user's channel to learn from yet, so the news ranking is untested.
"""
import re
import clipwatch

NAME, SHORT = "Morocco Foot", "حنا"
EARS = False

# Morocco's football, in the languages the clips come in
SUBJ = (r"(?<!صلاة )المغرب(?! العربي| الكبير| الفاسي)|مغربي|المغاربة|أسود الأطلس|اسود الاطلس|لقجع|وهبي|الركراكي|(?<!ال)حكيمي|(?<!\w)بونو|إبراهيم دياز|براهيم دياز|النصيري|زياش|أمرابط|أوناحي|صيباري|الخنوس|بوعدي|مزراوي|أكرد|رحيمي|الكعبي|"
        r"الوداد الرياضي|الرجاء الرياضي|نهضة بركان|الجيش الملكي|ملعب (?:الحسن الثاني|طنجة|مولاي عبد الله)|"
        r"maroc\b|marocain|marocaine|marruecos|marroqu|morocc|lions de l'atlas|atlas lions|leones del atlas|hakimi|bounou|brahim d[ií]az|ziyech|en-?nesyri|amrabat|ounahi|saibari|mazraoui|aguerd|bouaddi|lekjaa|ouahbi|regragui|wydad|raja casablanca")
FOOT = (r"منتخب|(?<!\w)(?:ال)?كرة|(?<!\w)(?:و|ل|ب)?(?:ال)?كرة|مباراة|لاعب|مدرب|ملعب|ملاعب|الكاف\b|كأس|مونديال|فيفا|الدوري|(?<!\w)(?:و|ب)?(?:ال)?نادي|(?<!\w)(?:ال)?هدف|الكرة الذهبية|أولمبي|الفوتسال|"
        r"foot|futbol|fútbol|soccer|stade|stadium|estadio|coupe|cup\b|mundial|selecci|sélection|national team|\bcan\b|\bcaf\b|fifa|ballon|balón|match|partido|goal|joueur|jugador|player|coach")


def feeds(gnews):
    F = {}
    for n, q in {"GN national team": "المنتخب المغربي", "GN lions": "أسود الأطلس", "GN stadiums": "ملاعب المغرب", "GN 2030": "المغرب مونديال 2030", "GN CAF": "الكاف المغرب",
                 "GN Egyptian media": "الإعلام المصري المنتخب المغربي", "GN Algerian media": "الإعلام الجزائري المنتخب المغربي", "GN Saudi": "بونو الهلال"}.items():
        F[n] = (gnews(q, "ar", "MA"), "INT")
    F["GN Spain"] = (gnews("Marruecos fútbol OR estadio OR mundial", "es", "ES"), "ES")
    F["GN France"] = (gnews("équipe du Maroc football OR stade", "fr", "FR"), "FR")
    F["GN English"] = (gnews("Morocco football OR stadium", "en", "GB"), "INT")
    return F


BEATS = ("أشرف حكيمي", "إبراهيم دياز", "ياسين بونو", "أيوب بوعدي", "إسماعيل الصيباري", "عز الدين أوناحي", "يوسف النصيري", "محمد وهبي", "فوزي لقجع", "ملعب الحسن الثاني", "نهائي مونديال 2030 المغرب",
         "المنتخب المغربي لأقل من", "كأس إفريقيا 2028 المغرب", "الكرة الذهبية الإفريقية", "الوداد الرياضي", "الرجاء الرياضي", "نهضة بركان", "محترف مغربي")

WORDS = [   # (points, label, pattern): what a clip is about
    (40, "كيهضرو على المغرب", SUBJ),
    (28, "الملاعب ومونديال 2030", r"ملعب|ملاعب|2030|stade|stadium|estadio"),
    (26, "المنتخب", r"منتخب|أسود الأطلس|national team|selecci|équipe|مونديال|كأس"),
    (26, "لاعب مغربي", r"حكيمي|بونو|دياز|النصيري|زياش|أمرابط|أوناحي|صيباري|بوعدي|مزراوي|hakimi|bounou|brahim|ziyech|nesyri|amrabat|ounahi|saibari|mazraoui|bouaddi"),
    (24, "محلل ولا إعلامي كيهضر", r"محلل|إعلامي|اعلامي|صحفي|على المباشر|يعترف|ينبهر|منبهر|صدمة|reacts?|réaction|reacción|analys|debate|débat|opinion"),
    (18, "جدل ومنافسة", r"الجزائر|مصر|السنغال|تونس|إسبانيا|الطاس|فضيحة|غضب|polémi|scandal|controvers|españa|senegal|sénégal|algeri|algéri"),
]
DULL = re.compile(r"ملخص|أهداف|اهداف|بث مباشر|البث المباشر|highlights|full match|résumé|resumen|goals\b|fifa 2[5-7]\b|efootball|\bpes\b|gameplay|futsal live|أغنية|song\b|judo|جودو|كوريا الجنوبية|التقاعد|المعاشات", re.I)

# channel id, country. Small and mid-size people and shows first; checked on 22 Dec 2026
ABROAD = {
    "كورة كاش": ("UCZI4i5DCeIPZiod2mMcVMeQ", "EG"), "Ahmed Sharkawy": ("UCguQeIOsj9Pqt1h2B24nhrw", "EG"), "المدرب الخام": ("UCzHkbK3pO6LoKJ48khL2aYQ", "EG"), "احمد الاهلاوي": ("UCz84eHwjnQAXha6wBhCRbbQ", "EG"),
    "قناة أحمد سعيد": ("UCue7RCufgMOXh9uefUy-PnA", "EG"), "شوبير": ("UC-7KIMfFLZ5gEafVZ_3HuUg", "EG"), "الكورة مع فايق": ("UCjRue9Al0EBMV4dh17gir-Q", "EG"), "ONTime Sports": ("UCKDpgAqxLXCt9tJwWaZS8CQ", "EG"),
    "Bayari": ("UCZOOTnA0uHHldfweqCEltYA", "TN"), "Bayari Seinsï": ("UC7RsoFxcMhFja_TMoxv5gog", "TN"), "Diwan Sport": ("UCrsQZt3wEaxM-WzWo1J6h3w", "TN"), "Sport Mosaique": ("UC0tFnCOms-BMn_GW23O_9Rw", "TN"),
    "إسلام سبورت": ("UCUatamPFxsOlfqC19rfUV_A", "DZ"), "Echorouk News": ("UCI1x-9TX2eCgrBzZGJLeyNQ", "DZ"),
    "العربية رياضة": ("UCPouLo2m3nmjg_GWLOgDTgQ", "SA"), "ÖZ10": ("UCgZ-29u4mLDadhzELP-byfA", "SA"),
    "After Foot": ("UCUdwSuEopnWNpibR9-dgciw", "FR"), "L'ÉQUIPE": ("UCyIV8rkza5Uk_sJIhqilBvQ", "FR"), "FOOT ACTU FR": ("UCwl4R2F1YDeo8nyy6N1PgGg", "FR"), "3ème mi-temps": ("UC_-ko2pJV_44sBCLa2f4sWA", "FR"),
    "Chiringuito Inside": ("UCznSLkPhcORf0JhonB7Aegg", "ES"), "Diario AS": ("UCXISYK3xagaK5DHnhQ4X0hw", "ES"), "Jorge Ramos y su Banda": ("UCgKUKRhh4Rha-k6HRt3mkPA", "ES"),
    "Sky Sports News": ("UCcw05gGzjLIs5dnxGkQHMvw", "GB"), "wiwsport": ("UCHn5YpOue63hcWMtICpYnKA", "SN"), "Top 5 Foot TV": ("UCcksIIIFb7KZThPRZ1cnLyQ", "SN"),
}
SOCIAL = {
    "Chiringuito Inside": ("ES", "elchiringuitotv", "elchiringuitotv"), "Diwan Sport": ("TN", "diwansport", "diwansport"), "Mosaique FM": ("TN", "mosaiquefm", "mosaiquefm"),
    "إبراهيم فايق": ("EG", "", "ibrahimfayek"), "Partidazo COPE": ("ES", "", "partidazocope"), "wiwsport": ("SN", "", "wiwsport"),
}

RE_SUBJ = re.compile(SUBJ, re.I)
SCOUT = {
    "WATCHED": {"TFK SPORTS": "UCzcfr91yBYP10dsTCKyyg3g", "BOTOLA TV": "UC3hVWVV0z_FwITaqSVsK63A"},   # Moroccan channels doing the same: did they cover it?
    "FEEDS": feeds, "BEATS": BEATS,
    "LEARNED": 2, "BEAT_FIT": 2,     # nothing to learn from yet: only football headlines naming Morocco or its players
    "YTQ": ["المنتخب المغربي", "محلل مصري المغرب", "محلل جزائري المنتخب المغربي", "ملاعب المغرب", "حكيمي", "Morocco football", "équipe du Maroc", "selección de Marruecos"],
    "CATS": [
        ("stadiums / 2030", 25, r"ملعب|ملاعب|2030|stade|stadium|estadio"),
        ("players", 24, r"حكيمي|بونو|دياز|النصيري|زياش|أمرابط|أوناحي|صيباري|بوعدي|hakimi|bounou|brahim|ziyech|nesyri|amrabat|ounahi|saibari|bouaddi"),
        ("national team", 23, r"منتخب|أسود الأطلس|وهبي|الركراكي|national team|selecci|équipe|lions"),
        ("CAF / FIFA rows", 22, r"الكاف\b|الطاس|فيفا|لقجع|\bcaf\b|fifa|lekjaa"),
        ("clubs", 14, r"الوداد|الرجاء|بركان|الجيش الملكي|wydad|raja"),
        ("other football", 10, r"."),
    ],
    "RIVAL": re.compile(r"الجزائر|مصر|المصري|السنغال|تونس|إسبانيا|السعودي|españa|senegal|sénégal|alg[ée]ri|egypt|spain", re.I),
    "STRONG": re.compile(r"أول|يتصدر|قياسي|تاريخي|أفضل|يعترف|ينبهر|صدمة|غضب|فضيحة|يرد|يهاجم|رسميا|record|historique|histórico|polémi|scandal", re.I),
    "CLASH": re.compile(r"يهاجم|يرد|غضب|فضيحة|أزمة|يعترف|ينتقد|صدمة|الطاس|polémi|scandal|furie|controvers|attack|slams?", re.I),
    "RISKY": [(30, "match page, TV times or result only", r"بث مباشر|القناة الناقلة|القنوات الناقلة|موعد|التشكيل|توقيت|en direct|en vivo|live stream|where to watch|à quelle heure|dónde ver"), (8, "graphic / deaths", r"مقتل|جثة|وفاة|muert|mort\b|death")],
    "CORE": re.compile(r"(?=.*(?:" + SUBJ + r"))(?=.*(?:" + FOOT + r"|حكيمي|بونو|دياز|النصيري|أسود الأطلس|hakimi|bounou|brahim|lions))", re.I),
}

CLIPWATCH = {
    "CHANNELS": ABROAD, "ABROAD": ABROAD, "BUSY": ("After Foot", "L'ÉQUIPE", "Sky Sports News"), "SOCIAL": SOCIAL, "NAMES_MOROCCO": RE_SUBJ, "READ_TEXT": False, "KINDS": ("UULF", "UUSH"),
    "CLIP": WORDS, "DULL": DULL, "NOT_FROM": "Morocco", "NOT_TALK": re.compile(r"(?<!\w)(?:ديال|ديالنا|غادي|كيفاش|بزاف|دابا|واش|مزيان)(?!\w)|^Anas Tube$|بنالتي سبورت"),
    "VIRAL": ["محلل مصري المغرب", "الإعلام المصري المنتخب المغربي", "محلل جزائري المنتخب المغربي", "الإعلام الجزائري أسود الأطلس", "محلل تونسي المغرب", "محلل سعودي المنتخب المغربي", "الإعلام القطري المغرب", "عراقي المغرب المنتخب",
              "ليبي المغرب كرة", "ملاعب المغرب انبهار", "أجنبي ملاعب المغرب", "بونو الإعلام السعودي", "حكيمي الإعلام العربي", "Morocco stadium reaction", "Morocco football reaction", "Maroc football débat", "Marruecos estadio mundial", "Marruecos selección análisis"],
}
