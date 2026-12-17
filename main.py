
import hashlib
import time

from flask import Flask, jsonify, render_template, request
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from benchmark import run_benchmark

from password_checker import (
    analyze_password,
    estimate_cracking_time,
)

app = Flask(__name__)
hasher = PasswordHasher()


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/analyze", methods=["POST"])
def analyze():
    data = request.get_json(silent=True) or {}
    password = data.get("password", "")

    if not isinstance(password, str) or not password:
        return jsonify({"error": "Adj meg egy tesztjelszót."}), 400

    score, strength, feedback = analyze_password(password)
    slow, fast = estimate_cracking_time(password)

    return jsonify({
        "score": score,
        "strength": strength,
        "feedback": feedback,
        "slow_seconds": f"{slow:.2e}",
        "fast_seconds": f"{fast:.2e}",
        "note": "Az időbecslés elméleti, nem valós garancia."
    })


@app.route("/api/sha256", methods=["POST"])
def sha256_hash():
    data = request.get_json(silent=True) or {}
    text = data.get("text", "")

    if not isinstance(text, str) or not text:
        return jsonify({"error": "Adj meg egy tesztszöveget."}), 400

    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return jsonify({"hash": digest})


@app.route("/api/argon2id", methods=["POST"]) #alapmeretezett - time cost - 3 memory cost - 64MiB paralellism - 4 salt 16 bajtos
def argon2id_hash():
    data = request.get_json(silent=True) or {}
    password = data.get("password", "")

    if not isinstance(password, str) or not password:
        return jsonify({"error": "Adj meg egy tesztjelszót."}), 400

    password_hash = hasher.hash(password)

    try:
        verified = hasher.verify(password_hash, password)
    except VerifyMismatchError:
        verified = False

    return jsonify({
        "hash": password_hash,
        "verified": verified,
        "note": "A hash bemutató célú; valódi jelszót ne küldj erre a tesztoldalra."
    })


@app.route("/api/argon2id/verify", methods=["POST"])
def verify_argon2id():
    data = request.get_json(silent=True) or {}
    password = data.get("password", "")
    password_hash = data.get("hash", "")

    if not isinstance(password, str) or not isinstance(password_hash, str):
        return jsonify({"error": "Érvénytelen adat."}), 400

    if not password or not password_hash:
        return jsonify({"error": "A jelszó és a hash is szükséges."}), 400

    try:
        verified = hasher.verify(password_hash, password)
    except VerifyMismatchError:
        verified = False
    except Exception:
        return jsonify({"error": "A hash nem ellenőrizhető."}), 400

    return jsonify({"verified": verified})


@app.route("/api/simulate-crack", methods=["POST"])
def simulate_crack():
    data = request.get_json(silent=True) or {}
    password = data.get("password", "")

    if not isinstance(password, str) or not password:
        return jsonify({
            "error": "Adj meg egy tesztjelszót."
        }), 400

    if len(password) > 128:
        return jsonify({
            "error": "A tesztjelszó legfeljebb 128 karakter lehet."
        }), 400

    candidates = [
        "password",
        "123456",
        "Korte123",
        "qwerty",
        "admin123",
        "Hello123",
        "Jelszo123",
        "BiztonsagosTeszt!2026",
    ]

    sha_target = hashlib.sha256(
        password.encode("utf-8")
    ).hexdigest()

    sha_found = False
    sha_match = None
    sha_attempts = 0

    sha_start = time.perf_counter()

    for candidate in candidates:
        sha_attempts += 1
        candidate_hash = hashlib.sha256(
            candidate.encode("utf-8")
        ).hexdigest()

        if candidate_hash == sha_target:
            sha_found = True
            sha_match = candidate
            break

    sha_elapsed_ms = (
        time.perf_counter() - sha_start
    ) * 1000

   
    argon_target = hasher.hash(password)

    argon_found = False
    argon_match = None
    argon_attempts = 0

    argon_start = time.perf_counter()

    for candidate in candidates:
        argon_attempts += 1

        try:
            hasher.verify(argon_target, candidate)
            argon_found = True
            argon_match = candidate
            break
        except VerifyMismatchError:
            continue
        except Exception:
            app.logger.exception(
                "Argon2id ellenőrzési hiba a szimulációban."
            )
            return jsonify({
                "error": "Az Argon2id ellenőrzés nem sikerült."
            }), 500

    argon_elapsed_ms = (
        time.perf_counter() - argon_start
    ) * 1000

    return jsonify({
        "candidate_count": len(candidates),
        "sha256": {
            "found": sha_found,
            "matched_candidate": sha_match,
            "attempts": sha_attempts,
            "elapsed_ms": round(sha_elapsed_ms, 4),
        },
        "argon2id": {
            "found": argon_found,
            "matched_candidate": argon_match,
            "attempts": argon_attempts,
            "elapsed_ms": round(argon_elapsed_ms, 4),
        },
        "note": (
            "Oktatási szimuláció rögzített tesztlistával. "
            "Az időeredmények egyetlen futás eredményei, "
            "nem általános feltörési időbecslések."
        ),
    })


@app.route("/api/benchmark", methods=["POST"])
def benchmark_api():
    data = request.get_json(silent=True) or {}

    try:
        result = run_benchmark(
            memory_kib=data.get("memory_kib", 8192),
            time_cost=data.get("time_cost", 1),
            parallelism=data.get("parallelism", 1),
            runs=data.get("runs", 3),
        )
        return jsonify(result)

    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    except MemoryError:
        return jsonify({
            "error": "A méréshez nem áll rendelkezésre elegendő memória."
        }), 503

@app.route("/api/crack-simulation", methods=["POST"])
def crack_simulation():
    data = request.get_json(silent=True) or {}
    password = data.get("password")

    if not isinstance(password, str) or not password:
        return jsonify({"error": "Adj meg egy tesztjelszót!"}), 400

    if len(password) > 128:
        return jsonify({"error": "A tesztjelszó legfeljebb 128 karakter lehet."}), 400

    # Helyi, oktatási célú tesztjelöltek.
    candidates = [
        "123456",
        "password",
        "Korte123",
        "alma2026",
        "SecureLab!2026",
    ]

    # SHA-256 összehasonlítás
    target_sha = hashlib.sha256(password.encode("utf-8")).hexdigest()
    sha_found = None
    sha_attempts = 0

    start = time.perf_counter()

    for candidate in candidates:
        sha_attempts += 1
        candidate_hash = hashlib.sha256(
            candidate.encode("utf-8")
        ).hexdigest()

        if candidate_hash == target_sha:
            sha_found = candidate
            break

    sha_elapsed = (time.perf_counter() - start) * 1000

    target_argon = hasher.hash(password)
    argon_found = None
    argon_attempts = 0

    start = time.perf_counter()

    for candidate in candidates:
        argon_attempts += 1

        try:
            if hasher.verify(target_argon, candidate):
                argon_found = candidate
                break
        except VerifyMismatchError:
            pass

    argon_elapsed = (time.perf_counter() - start) * 1000

    return jsonify({
        "candidate_count": len(candidates),
        "sha256": {
            "found": sha_found is not None,
            "candidate": sha_found,
            "attempts": sha_attempts,
            "elapsed_ms": round(sha_elapsed, 3),
        },
        "argon2id": {
            "found": argon_found is not None,
            "candidate": argon_found,
            "attempts": argon_attempts,
            "elapsed_ms": round(argon_elapsed, 3),
        },
        "note": "A teszt kizárólag helyi, rögzített jelöltlistát használ."
    })

if __name__ == "__main__":
    app.run(debug=False)
