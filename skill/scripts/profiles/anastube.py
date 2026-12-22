"""Anas Tube: the channel the radar was first built for. Everything it needs is the default in scout.py and clipwatch.py, plus the TikTok and Instagram accounts below."""
import re
import clipwatch

NAME, SHORT = "Anas Tube", "أنس"
EARS = False

# name: (country, tiktok user, instagram user). Each one answered with fresh posts on 21 Dec 2026. Read by social.py: public embed pages, no login.
SOCIAL = {
    "Ennahar": ("DZ", "ennhar.tv", ""), "AL24": ("DZ", "al24newstv", ""), "Dzair Tube": ("DZ", "", "dzairtube"), "Dzair Actu": ("DZ", "", "dzairactu"),
    "Anouar Malek": ("DZ", "", "anwarmalek"), "Ramzi Tales": ("DZ", "", "ramzi.tales"), "Lamine BML": ("DZ", "", "lamine__bml"), "L'Algerie mon amour": ("DZ", "lalgerie.monamour", ""),
    "DZ News": ("DZ", "dznews", ""), "kasar521": ("DZ", "kasar521", ""), "nacm6269": ("DZ", "nacm6269", ""), "no_sense007": ("DZ", "no_sense007", ""), "Mosaique FM": ("TN", "mosaiquefm", "mosaiquefm"),
}
# 19-25 Nov replay: these put his story in the top 10 for 16 of 56 videos instead of 12, and lost none
SCOUT = {"TELEGRAM": ("hespress", "AlarabyTelevision", "alarabiya", "alhadath", "AlMashhadMedia", "ajanews", "rtarabictelegram", "sputnik_arabic",
                      "AsharqNews", "France24_ar", "trtarabi", "almayadeen", "alakhbar_news")}
# keep a post only if its caption is about one of his subjects (every group in clipwatch.CLIP worth 20 points or more)
CLIPWATCH = {"SOCIAL": SOCIAL, "NAMES_MOROCCO": re.compile("|".join(p for pts, _, p in clipwatch.CLIP if pts >= 20), re.I)}
