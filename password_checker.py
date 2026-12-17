
import re

COMMON_PASSWORDS = {
    "123456",
    "password",
    "password123",
    "qwerty",
    "admin123",
    "jelszo123",
}


def analyze_password(password):
    score = 0
    feedback = []

    # 1. Jelszó hossza
    if len(password) >= 16:
        score += 4
        feedback.append("A jelszó hossza nagyon jó.")
    elif len(password) >= 12:
        score += 3
        feedback.append("A jelszó hossza megfelelő.")
    elif len(password) >= 8:
        score += 2
        feedback.append("A jelszó lehetne hosszabb.")
    else:
        feedback.append("A jelszó túl rövid.")

    # 2. Karaktertípusok
    if any(c.islower() for c in password):
        score += 1
        feedback.append("Tartalmaz kisbetűt.")

    if any(c.isupper() for c in password):
        score += 1
        feedback.append("Tartalmaz nagybetűt.")

    if any(c.isdigit() for c in password):
        score += 1
        feedback.append("Tartalmaz számot.")

    if any(not c.isalnum() and not c.isspace()
           for c in password):
        score += 1
        feedback.append("Tartalmaz speciális karaktert.")

    # 3. Gyakori jelszavak
    if password.lower() in COMMON_PASSWORDS:
        score = max(0, score - 5)
        feedback.append("Figyelem: gyakori jelszó!")

    # 4. Ismétlődő karakterek
    if re.search(r"(.)\1{2,}", password):
        score = max(0, score - 2)
        feedback.append("Túl sok egymást követő ismétlődő karakter.")

    # 5. Egyszerű számsorozatok
    if re.search(
        r"1234|2345|3456|4567|5678|6789|qwerty",
        password.lower()
    ):
        score = max(0, score - 2)
        feedback.append("Egyszerű, kiszámítható mintát tartalmaz.")

    score = min(score, 8)

    if score <= 2:
        strength = "Gyenge"
    elif score <= 4:
        strength = "Közepes"
    elif score <= 6:
        strength = "Erős"
    else:
        strength = "Nagyon erős"

    return score, strength, feedback


def estimate_cracking_time(password):
    charset = 0

    if any(c.islower() for c in password):
        charset += 26
    if any(c.isupper() for c in password):
        charset += 26
    if any(c.isdigit() for c in password):
        charset += 10
    if any(not c.isalnum() and not c.isspace()
           for c in password):
        charset += 33

    if charset == 0:
        return 0, 0

    combinations = charset ** len(password)

    # Két szemléltető próbálkozási sebesség
    slow_seconds = combinations / 1_000
    fast_seconds = combinations / 1_000_000_000

    return slow_seconds, fast_seconds
