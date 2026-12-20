# Copyright (c) 2026 Quello. All rights reserved.
"""Built-in, free Quello achievement definitions and translations."""

LANGUAGES = ("en", "ru", "de", "fr", "it")
CATEGORIES = ("participation", "consistency", "special", "milestones")
RARITIES = ("common", "uncommon", "rare", "epic", "legendary")

CATEGORY_NAMES = {
    "en": {"participation": "Participation", "consistency": "Consistency / Streaks", "special": "Special", "milestones": "Milestones"},
    "ru": {"participation": "\u0423\u0447\u0430\u0441\u0442\u0438\u0435", "consistency": "\u0420\u0435\u0433\u0443\u043b\u044f\u0440\u043d\u043e\u0441\u0442\u044c / \u0421\u0435\u0440\u0438\u0438", "special": "\u041e\u0441\u043e\u0431\u044b\u0435", "milestones": "\u0414\u043e\u0441\u0442\u0438\u0436\u0435\u043d\u0438\u044f-\u0440\u0443\u0431\u0435\u0436\u0438"},
    "de": {"participation": "Teilnahme", "consistency": "Beständigkeit / Serien", "special": "Besondere", "milestones": "Meilensteine"},
    "fr": {"participation": "Participation", "consistency": "Régularité / Séries", "special": "Spéciaux", "milestones": "Jalons"},
    "it": {"participation": "Partecipazione", "consistency": "Costanza / Serie", "special": "Speciali", "milestones": "Traguardi"},
}
RARITY_NAMES = {
    "en": {"common": "Common", "uncommon": "Uncommon", "rare": "Rare", "epic": "Epic", "legendary": "Legendary"},
    "ru": {"common": "\u041e\u0431\u044b\u0447\u043d\u043e\u0435", "uncommon": "\u041d\u0435\u043e\u0431\u044b\u0447\u043d\u043e\u0435", "rare": "\u0420\u0435\u0434\u043a\u043e\u0435", "epic": "\u042d\u043f\u0438\u0447\u0435\u0441\u043a\u043e\u0435", "legendary": "\u041b\u0435\u0433\u0435\u043d\u0434\u0430\u0440\u043d\u043e\u0435"},
    "de": {"common": "Gewöhnlich", "uncommon": "Ungewöhnlich", "rare": "Selten", "epic": "Episch", "legendary": "Legendär"},
    "fr": {"common": "Commun", "uncommon": "Inhabituel", "rare": "Rare", "epic": "Épique", "legendary": "Légendaire"},
    "it": {"common": "Comune", "uncommon": "Non comune", "rare": "Raro", "epic": "Epico", "legendary": "Leggendario"},
}

# ``metric`` values are derived from unique QOTD answer rows, never raw message count.
# Special achievements are visible in the catalogue but remain inactive until their
# exact time/count conditions are explicitly configured.
ACHIEVEMENTS = [
    {"key":"first_answer", "category":"participation", "rarity":"common", "metric":"answers", "target":1,
     "names":{"en":"First Answer","ru":"\u041f\u0435\u0440\u0432\u044b\u0439 \u043e\u0442\u0432\u0435\u0442","de":"Erste Antwort","fr":"Première réponse","it":"Prima risposta"},
     "descriptions":{"en":"Answer your first Question of the Day.","ru":"\u041e\u0442\u0432\u0435\u0442\u044c \u043d\u0430 \u0441\u0432\u043e\u0439 \u043f\u0435\u0440\u0432\u044b\u0439 \u0432\u043e\u043f\u0440\u043e\u0441 \u0434\u043d\u044f.","de":"Beantworte deine erste Frage des Tages.","fr":"Réponds à ta première question du jour.","it":"Rispondi alla tua prima domanda del giorno."}},
    {"key":"getting_started", "category":"participation", "rarity":"common", "metric":"answers", "target":5,
     "names":{"en":"Getting Started","ru":"\u041d\u0430\u0447\u0430\u043b\u043e \u043f\u043e\u043b\u043e\u0436\u0435\u043d\u043e","de":"Der Anfang ist gemacht","fr":"Bon départ","it":"Primi passi"},
     "descriptions":{"en":"Answer 5 different QOTDs.","ru":"\u041e\u0442\u0432\u0435\u0442\u044c \u043d\u0430 5 \u0440\u0430\u0437\u043d\u044b\u0445 QOTD.","de":"Beantworte 5 verschiedene QOTDs.","fr":"Réponds à 5 QOTD différents.","it":"Rispondi a 5 QOTD diversi."}},
    {"key":"active_member", "category":"participation", "rarity":"uncommon", "metric":"answers", "target":25,
     "names":{"en":"Active Member","ru":"\u0410\u043a\u0442\u0438\u0432\u043d\u044b\u0439 \u0443\u0447\u0430\u0441\u0442\u043d\u0438\u043a","de":"Aktives Mitglied","fr":"Membre actif","it":"Membro attivo"},
     "descriptions":{"en":"Answer 25 different QOTDs.","ru":"\u041e\u0442\u0432\u0435\u0442\u044c \u043d\u0430 25 \u0440\u0430\u0437\u043d\u044b\u0445 QOTD.","de":"Beantworte 25 verschiedene QOTDs.","fr":"Réponds à 25 QOTD différents.","it":"Rispondi a 25 QOTD diversi."}},
    {"key":"community_voice", "category":"participation", "rarity":"rare", "metric":"answers", "target":100,
     "names":{"en":"Community Voice","ru":"\u0413\u043e\u043b\u043e\u0441 \u0441\u043e\u043e\u0431\u0449\u0435\u0441\u0442\u0432\u0430","de":"Stimme der Community","fr":"Voix de la communauté","it":"Voce della community"},
     "descriptions":{"en":"Answer 100 different QOTDs.","ru":"\u041e\u0442\u0432\u0435\u0442\u044c \u043d\u0430 100 \u0440\u0430\u0437\u043d\u044b\u0445 QOTD.","de":"Beantworte 100 verschiedene QOTDs.","fr":"Réponds à 100 QOTD différents.","it":"Rispondi a 100 QOTD diversi."}},
    {"key":"qotd_veteran", "category":"participation", "rarity":"legendary", "metric":"answers", "target":500,
     "names":{"en":"QOTD Veteran","ru":"\u0412\u0435\u0442\u0435\u0440\u0430\u043d QOTD","de":"QOTD-Veteran","fr":"Vétéran QOTD","it":"Veterano QOTD"},
     "descriptions":{"en":"Answer 500 different QOTDs.","ru":"\u041e\u0442\u0432\u0435\u0442\u044c \u043d\u0430 500 \u0440\u0430\u0437\u043d\u044b\u0445 QOTD.","de":"Beantworte 500 verschiedene QOTDs.","fr":"Réponds à 500 QOTD différents.","it":"Rispondi a 500 QOTD diversi."}},
    {"key":"three_in_a_row", "category":"consistency", "rarity":"common", "metric":"streak", "target":3,
     "names":{"en":"Three in a Row","ru":"\u0422\u0440\u0438 \u0434\u043d\u044f \u043f\u043e\u0434\u0440\u044f\u0434","de":"Drei Tage in Folge","fr":"Trois jours de suite","it":"Tre giorni di fila"},
     "descriptions":{"en":"Keep an answer streak for 3 consecutive UTC days.","ru":"\u041f\u043e\u0434\u0434\u0435\u0440\u0436\u0438\u0432\u0430\u0439 \u0441\u0435\u0440\u0438\u044e \u043e\u0442\u0432\u0435\u0442\u043e\u0432 3 \u0434\u043d\u044f \u043f\u043e\u0434\u0440\u044f\u0434 \u043f\u043e UTC.","de":"Halte eine Antwortserie an 3 aufeinanderfolgenden UTC-Tagen.","fr":"Maintiens une série de réponses pendant 3 jours UTC consécutifs.","it":"Mantieni una serie di risposte per 3 giorni UTC consecutivi."}},
    {"key":"weekly_habit", "category":"consistency", "rarity":"uncommon", "metric":"streak", "target":7,
     "names":{"en":"Weekly Habit","ru":"\u041f\u0440\u0438\u0432\u044b\u0447\u043a\u0430 \u043d\u0435\u0434\u0435\u043b\u0438","de":"Wöchentliche Gewohnheit","fr":"Habitude hebdomadaire","it":"Abitudine settimanale"},
     "descriptions":{"en":"Keep an answer streak for 7 consecutive UTC days.","ru":"\u041f\u043e\u0434\u0434\u0435\u0440\u0436\u0438\u0432\u0430\u0439 \u0441\u0435\u0440\u0438\u044e \u043e\u0442\u0432\u0435\u0442\u043e\u0432 7 \u0434\u043d\u0435\u0439 \u043f\u043e\u0434\u0440\u044f\u0434 \u043f\u043e UTC.","de":"Halte eine Antwortserie an 7 aufeinanderfolgenden UTC-Tagen.","fr":"Maintiens une série de réponses pendant 7 jours UTC consécutifs.","it":"Mantieni una serie di risposte per 7 giorni UTC consecutivi."}},
    {"key":"dedicated", "category":"consistency", "rarity":"rare", "metric":"streak", "target":14,
     "names":{"en":"Dedicated","ru":"\u041f\u0440\u0435\u0434\u0430\u043d\u043d\u044b\u0439 \u0434\u0435\u043b\u0443","de":"Engagiert","fr":"Assidu","it":"Costante"},
     "descriptions":{"en":"Keep an answer streak for 14 consecutive UTC days.","ru":"\u041f\u043e\u0434\u0434\u0435\u0440\u0436\u0438\u0432\u0430\u0439 \u0441\u0435\u0440\u0438\u044e \u043e\u0442\u0432\u0435\u0442\u043e\u0432 14 \u0434\u043d\u0435\u0439 \u043f\u043e\u0434\u0440\u044f\u0434 \u043f\u043e UTC.","de":"Halte eine Antwortserie an 14 aufeinanderfolgenden UTC-Tagen.","fr":"Maintiens une série de réponses pendant 14 jours UTC consécutifs.","it":"Mantieni una serie di risposte per 14 giorni UTC consecutivi."}},
    {"key":"unstoppable", "category":"consistency", "rarity":"epic", "metric":"streak", "target":30,
     "names":{"en":"Unstoppable","ru":"\u041d\u0435 \u043e\u0441\u0442\u0430\u043d\u043e\u0432\u0438\u0442\u044c","de":"Unaufhaltsam","fr":"Inarrêtable","it":"Inarrestabile"},
     "descriptions":{"en":"Keep an answer streak for 30 consecutive UTC days.","ru":"\u041f\u043e\u0434\u0434\u0435\u0440\u0436\u0438\u0432\u0430\u0439 \u0441\u0435\u0440\u0438\u044e \u043e\u0442\u0432\u0435\u0442\u043e\u0432 30 \u0434\u043d\u0435\u0439 \u043f\u043e\u0434\u0440\u044f\u0434 \u043f\u043e UTC.","de":"Halte eine Antwortserie an 30 aufeinanderfolgenden UTC-Tagen.","fr":"Maintiens une série de réponses pendant 30 jours UTC consécutifs.","it":"Mantieni una serie di risposte per 30 giorni UTC consecutivi."}},
    {"key":"long_term_member", "category":"consistency", "rarity":"legendary", "metric":"streak", "target":100,
     "names":{"en":"Long-Term Member","ru":"\u041f\u043e\u0441\u0442\u043e\u044f\u043d\u043d\u044b\u0439 \u0443\u0447\u0430\u0441\u0442\u043d\u0438\u043a","de":"Langjähriges Mitglied","fr":"Membre de longue date","it":"Membro di lunga data"},
     "descriptions":{"en":"Keep an answer streak for 100 consecutive UTC days.","ru":"\u041f\u043e\u0434\u0434\u0435\u0440\u0436\u0438\u0432\u0430\u0439 \u0441\u0435\u0440\u0438\u044e \u043e\u0442\u0432\u0435\u0442\u043e\u0432 100 \u0434\u043d\u0435\u0439 \u043f\u043e\u0434\u0440\u044f\u0434 \u043f\u043e UTC.","de":"Halte eine Antwortserie an 100 aufeinanderfolgenden UTC-Tagen.","fr":"Maintiens une série de réponses pendant 100 jours UTC consécutifs.","it":"Mantieni una serie di risposte per 100 giorni UTC consecutivi."}},
    {"key":"early_bird", "category":"special", "rarity":"uncommon", "metric":"early_bird", "target":1,
     "names":{"en":"Early Bird","ru":"\u0420\u0430\u043d\u043d\u044f\u044f \u043f\u0442\u0430\u0448\u043a\u0430","de":"Früher Vogel","fr":"Lève-tôt","it":"Mattiniero"},
     "descriptions":{"en":"Answer the daily QOTD between 04:00 and 11:59 (server timezone).","ru":"\u041e\u0442\u0432\u0435\u0442\u044c \u043d\u0430 \u0441\u0435\u0433\u043e\u0434\u043d\u044f\u0448\u043d\u0438\u0439 QOTD \u0441 4:00 \u0434\u043e 11:59 \u043f\u043e \u0447\u0430\u0441\u043e\u0432\u043e\u043c\u0443 \u043f\u043e\u044f\u0441\u0443 \u0441\u0435\u0440\u0432\u0435\u0440\u0430.","de":"Antworte zwischen 04:00 und 11:59 Uhr (Serverzeitzone) auf das tägliche QOTD.","fr":"Réponds au QOTD du jour entre 04:00 et 11:59 (fuseau du serveur).","it":"Rispondi al QOTD del giorno tra le 04:00 e le 11:59 (fuso orario del server)."}},
    {"key":"quick_thinker", "category":"special", "rarity":"rare", "metric":"quick_thinker", "target":1,
     "names":{"en":"Quick Thinker","ru":"\u0411\u044b\u0441\u0442\u0440\u0430\u044f \u043c\u044b\u0441\u043b\u044c","de":"Schnelldenker","fr":"Esprit vif","it":"Mente veloce"},
     "descriptions":{"en":"Answer a QOTD within 10 minutes of it being posted.","ru":"\u041e\u0442\u0432\u0435\u0442\u044c \u043d\u0430 QOTD \u0432 \u043f\u0435\u0440\u0432\u044b\u0435 10 \u043c\u0438\u043d\u0443\u0442 \u043f\u043e\u0441\u043b\u0435 \u043f\u0443\u0431\u043b\u0438\u043a\u0430\u0446\u0438\u0438.","de":"Antworte innerhalb von 10 Minuten nach Veröffentlichung auf ein QOTD.","fr":"Réponds à un QOTD dans les 10 minutes suivant sa publication.","it":"Rispondi a un QOTD entro 10 minuti dalla pubblicazione."}},
    {"key":"explorer", "category":"special", "rarity":"rare", "metric":"explorer", "target":5,
     "names":{"en":"Explorer","ru":"\u0418\u0441\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c","de":"Entdecker","fr":"Explorateur","it":"Esploratore"},
     "descriptions":{"en":"Answer QOTDs on 5 different servers with Quello.","ru":"\u041e\u0442\u0432\u0435\u0442\u044c \u043d\u0430 QOTD \u043d\u0430 5 \u0440\u0430\u0437\u043d\u044b\u0445 \u0441\u0435\u0440\u0432\u0435\u0440\u0430\u0445, \u0433\u0434\u0435 \u0443\u0441\u0442\u0430\u043d\u043e\u0432\u043b\u0435\u043d Quello.","de":"Antworte auf QOTDs auf 5 verschiedenen Servern mit Quello.","fr":"Réponds à des QOTD sur 5 serveurs différents où Quello est installé.","it":"Rispondi ai QOTD su 5 server diversi dove è installato Quello."}},
    {"key":"night_owl", "category":"special", "rarity":"uncommon", "metric":"night_owl", "target":1,
     "names":{"en":"Night Owl","ru":"\u041d\u043e\u0447\u043d\u0430\u044f \u0441\u043e\u0432\u0430","de":"Nachteule","fr":"Oiseau de nuit","it":"Nottambulo"},
     "descriptions":{"en":"Answer the daily QOTD between 23:00 and 03:59 (server timezone).","ru":"\u041e\u0442\u0432\u0435\u0442\u044c \u043d\u0430 \u0441\u0435\u0433\u043e\u0434\u043d\u044f\u0448\u043d\u0438\u0439 QOTD \u0441 23:00 \u0434\u043e 3:59 \u043f\u043e \u0447\u0430\u0441\u043e\u0432\u043e\u043c\u0443 \u043f\u043e\u044f\u0441\u0443 \u0441\u0435\u0440\u0432\u0435\u0440\u0430.","de":"Antworte zwischen 23:00 und 03:59 Uhr (Serverzeitzone) auf das tägliche QOTD.","fr":"Réponds au QOTD du jour entre 23:00 et 03:59 (fuseau du serveur).","it":"Rispondi al QOTD del giorno tra le 23:00 e le 03:59 (fuso orario del server)."}},
    {"key":"hundred_answers", "category":"milestones", "rarity":"uncommon", "metric":"answers", "target":100,
     "names":{"en":"100 Answers","ru":"100 \u043e\u0442\u0432\u0435\u0442\u043e\u0432","de":"100 Antworten","fr":"100 réponses","it":"100 risposte"},
     "descriptions":{"en":"Answer 100 different QOTDs.","ru":"\u041e\u0442\u0432\u0435\u0442\u044c \u043d\u0430 100 \u0440\u0430\u0437\u043d\u044b\u0445 QOTD.","de":"Beantworte 100 verschiedene QOTDs.","fr":"Réponds à 100 QOTD différents.","it":"Rispondi a 100 QOTD diversi."}},
    {"key":"365_answers", "category":"milestones", "rarity":"epic", "metric":"answers", "target":365,
     "names":{"en":"365 Answers","ru":"365 \u043e\u0442\u0432\u0435\u0442\u043e\u0432","de":"365 Antworten","fr":"365 réponses","it":"365 risposte"},
     "descriptions":{"en":"Answer 365 different QOTDs.","ru":"\u041e\u0442\u0432\u0435\u0442\u044c \u043d\u0430 365 \u0440\u0430\u0437\u043d\u044b\u0445 QOTD.","de":"Beantworte 365 verschiedene QOTDs.","fr":"Réponds à 365 QOTD différents.","it":"Rispondi a 365 QOTD diversi."}},
    {"key":"fifty_different_qotds", "category":"milestones", "rarity":"rare", "metric":"answers", "target":50,
     "names":{"en":"50 Different QOTDs","ru":"50 \u0440\u0430\u0437\u043d\u044b\u0445 QOTD","de":"50 verschiedene QOTDs","fr":"50 QOTD différents","it":"50 QOTD diversi"},
     "descriptions":{"en":"Answer 50 different QOTDs.","ru":"\u041e\u0442\u0432\u0435\u0442\u044c \u043d\u0430 50 \u0440\u0430\u0437\u043d\u044b\u0445 QOTD.","de":"Beantworte 50 verschiedene QOTDs.","fr":"Réponds à 50 QOTD différents.","it":"Rispondi a 50 QOTD diversi."}},
    {"key":"ten_achievements", "category":"milestones", "rarity":"epic", "metric":"unlocked", "target":10,
     "names":{"en":"10 Achievements Unlocked","ru":"\u041e\u0442\u043a\u0440\u044b\u0442\u043e 10 \u0434\u043e\u0441\u0442\u0438\u0436\u0435\u043d\u0438\u0439","de":"10 Erfolge freigeschaltet","fr":"10 succès débloqués","it":"10 obiettivi sbloccati"},
     "descriptions":{"en":"Unlock 10 other Quello achievements.","ru":"\u041e\u0442\u043a\u0440\u043e\u0439 10 \u0434\u0440\u0443\u0433\u0438\u0445 \u0434\u043e\u0441\u0442\u0438\u0436\u0435\u043d\u0438\u0439 Quello.","de":"Schalte 10 andere Quello-Erfolge frei.","fr":"Débloque 10 autres succès Quello.","it":"Sblocca altri 10 obiettivi Quello."}},
]

BY_KEY = {item["key"]: item for item in ACHIEVEMENTS}
