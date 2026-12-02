"""Valori ammessi e limiti di lunghezza condivisi da tutte le route.

Tenerli qui evita che registrazione, profilo, upload e modifica scheda
applichino regole diverse agli stessi campi.
"""

# Devono coincidere con le <option> del frontend (index.html)
ALLOWED_AREAS = frozenset({
    "Ingegneria",
    "Informatica",
    "Matematica",
    "Fisica",
    "Economia",
    "Medicina",
    "Giurisprudenza",
    "Altro",
})

ALLOWED_CATEGORIES = frozenset({
    "esercizi_pratici",
    "simulazione_esame",
    "domande_ripasso",
})

ALLOWED_DIFFICULTIES = frozenset({"base", "medio", "esame"})

# Limiti di lunghezza (title, keywords, description e bio coincidono con le colonne di models.py)
MAX_TITLE_LENGTH = 200
MAX_SUBJECT_LENGTH = 100
MAX_KEYWORDS_LENGTH = 255
MAX_DESCRIPTION_LENGTH = 100
MAX_BIO_LENGTH = 300

AREAS_ERROR = "Area non valida. Valori ammessi: " + ", ".join(sorted(ALLOWED_AREAS))
CATEGORIES_ERROR = "Categoria non valida. Valori ammessi: " + ", ".join(sorted(ALLOWED_CATEGORIES))
DIFFICULTIES_ERROR = "Difficoltà non valida. Valori ammessi: base, medio, esame"
