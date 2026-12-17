
const $ = (id) => document.getElementById(id);

async function postJSON(url, data) {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data)
  });

  const result = await response.json();

  if (!response.ok) {
    throw new Error(result.error || "Hiba történt a kérés során.");
  }

  return result;
}

function showError(id, error) {
  const element = $(id);
  if (element) {
    element.textContent = error.message || "Ismeretlen hiba.";
  }
}

function renderFeedback(items) {
  const list = $("feedbackList");
  if (!list) return;

  list.replaceChildren();

  items.forEach((message) => {
    const item = document.createElement("div");
    item.className = "feedback-item";
    item.textContent = message;
    list.appendChild(item);
  });
}

function renderChecks(score, password) {
  const checks = $("checks");
  if (!checks) return;

  const rules = [
    { ok: password.length >= 12, text: "Legalább 12 karakter" },
    {
      ok: /[a-záéíóöőúüű]/.test(password) &&
          /[A-ZÁÉÍÓÖŐÚÜŰ]/.test(password),
      text: "Kis- és nagybetűk"
    },
    {
      ok: /\d/.test(password) &&
          /[^A-Za-zÁÉÍÓÖŐÚÜŰáéíóöőúüű0-9\s]/.test(password),
      text: "Számok és szimbólumok"
    }
  ];

  checks.replaceChildren();

  rules.forEach((rule) => {
    const row = document.createElement("div");
    row.className = `check-row ${rule.ok ? "pass" : "fail"}`;

    const icon = document.createElement("span");
    icon.className = "check-icon";
    icon.textContent = rule.ok ? "✓" : "!";

    const label = document.createElement("span");
    label.textContent = rule.text;

    const status = document.createElement("span");
    status.className = "check-state";
    status.textContent = rule.ok ? "Teljesült" : "Javítandó";

    row.append(icon, label, status);
    checks.appendChild(row);
  });
}

async function renderAnalysis() {
  const password = $("passwordInput")?.value ?? "";

  if (!password) {
    $("resultIntro").textContent =
      "Adj meg egy tesztjelszót az elemzéshez.";
    return;
  }

  $("analyzeButton").disabled = true;
  $("resultIntro").textContent = "Elemzés folyamatban…";

  try {
    const result = await postJSON("/api/analyze", { password });

    $("strengthLabel").textContent = result.strength;
    $("scoreValue").textContent = result.score;
    $("strengthBar").style.width =
      `${(result.score / 8) * 100}%`;

    $("resultIntro").textContent =
      `${password.length} karakteres jelszó. ` +
      `Az értékelés: ${result.strength}.`;

    renderFeedback(result.feedback);
    renderChecks(result.score, password);

    $("crackTime").textContent =
      `1000 próba/mp: ${result.slow_seconds} másodperc`;

    $("crackDetails").textContent =
      `1 milliárd próba/mp: ${result.fast_seconds} másodperc. ` +
      result.note;
  } catch (error) {
    $("resultIntro").textContent = error.message;
  } finally {
    $("analyzeButton").disabled = false;
  }
}

$("analyzeButton")?.addEventListener("click", renderAnalysis);

$("passwordInput")?.addEventListener("keydown", (event) => {
  if (event.key === "Enter") renderAnalysis();
});

$("togglePassword")?.addEventListener("click", () => {
  const input = $("passwordInput");
  if (input) {
    input.type = input.type === "password" ? "text" : "password";
  }
});

$("sampleButton")?.addEventListener("click", () => {
  $("passwordInput").value = "Teli!Feny_47Kavics";
  renderAnalysis();
});

// SHA-256: a számítást a Python-szerver végzi.
$("shaButton")?.addEventListener("click", async () => {
  const output = $("shaOutput");
  output.textContent = "Hash készítése…";

  try {
    const result = await postJSON("/api/sha256", {
      text: $("shaInput").value
    });

    output.textContent = result.hash;
  } catch (error) {
    output.textContent = error.message;
  }
});

$("copySha")?.addEventListener("click", async () => {
  const button = $("copySha");
  const value = $("shaOutput")?.textContent ?? "";

  if (!value || value.includes("Hash készítése")) return;

  try {
    await navigator.clipboard.writeText(value);
    button.textContent = "Másolva ✓";
  } catch {
    button.textContent = "A másolás nem sikerült";
  }

  setTimeout(() => {
    button.textContent = "Hash másolása";
  }, 1800);
});

// Argon2id: a hash-t a Python készíti.
let lastArgonHash = "";

$("argonButton")?.addEventListener("click", async () => {
  const password = $("argonInput").value;

  if (!password) {
    $("argonStatus").textContent = "Adj meg egy tesztjelszót.";
    $("argonStatus").className = "status-message error";
    return;
  }

  const button = $("argonButton");
  button.disabled = true;
  button.textContent = "Hash készítése…";
  $("argonStatus").textContent = "Argon2id számítás folyamatban…";
  $("argonStatus").className = "status-message";

  try {
    const result = await postJSON("/api/argon2id", { password });

    lastArgonHash = result.hash;
    $("argonOutput").textContent = result.hash;
    $("verifyInput").value = password;

    $("argonStatus").textContent =
      "Elkészült az Argon2id hash. Most ellenőrizheted a jelszót.";
    $("argonStatus").className = "status-message success";
  } catch (error) {
    $("argonStatus").textContent = error.message;
    $("argonStatus").className = "status-message error";
  } finally {
    button.disabled = false;
    button.textContent = "Argon2id hash készítése";
  }
});

$("verifyButton")?.addEventListener("click", async () => {
  if (!lastArgonHash) {
    $("argonStatus").textContent =
      "Előbb készíts egy Argon2id hash-t.";
    $("argonStatus").className = "status-message error";
    return;
  }

  try {
    const result = await postJSON("/api/argon2id/verify", {
      password: $("verifyInput").value,
      hash: lastArgonHash
    });

    $("argonStatus").textContent = result.verified
      ? "Sikeres ellenőrzés: a jelszó egyezik."
      : "A jelszó nem egyezik.";

    $("argonStatus").className = result.verified
      ? "status-message success"
      : "status-message error";
  } catch (error) {
    $("argonStatus").textContent = error.message;
    $("argonStatus").className = "status-message error";
  }});


const benchButton = document.getElementById("benchButton");
const benchStatus = document.getElementById("benchStatus");
const benchResults = document.getElementById("benchResults");
const benchMeasurements = document.getElementById("benchMeasurements");
const benchEnvironment = document.getElementById("benchEnvironment");
const benchCsvButton = document.getElementById("benchCsvButton");

let lastBenchmark = null;

benchButton?.addEventListener("click", async () => {
    benchButton.disabled = true;
    benchResults.hidden = true;
    benchStatus.textContent = "Mérés folyamatban…";

    try {
        const response = await fetch("/api/benchmark", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                memory_kib: Number(
                    document.getElementById("benchMemory").value
                ),
                time_cost: Number(
                    document.getElementById("benchTime").value
                ),
                parallelism: Number(
                    document.getElementById("benchParallelism").value
                ),
                runs: Number(
                    document.getElementById("benchRuns").value
                )
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "A mérés nem sikerült.");
        }

        lastBenchmark = data;
        const stats = data.statistics_ms;

        document.getElementById("benchMean").textContent = stats.mean;
        document.getElementById("benchMedian").textContent = stats.median;
        document.getElementById("benchMin").textContent = stats.min;
        document.getElementById("benchMax").textContent = stats.max;
        document.getElementById("benchStd").textContent = stats.stdev;

        benchMeasurements.replaceChildren();

        data.measurements_ms.forEach((value, index) => {
            const item = document.createElement("li");
            item.textContent = `Futás ${index + 1}: ${value} ms`;
            benchMeasurements.appendChild(item);
        });

        benchEnvironment.textContent =
            `Python: ${data.environment.python_version}\n` +
            `Platform: ${data.environment.platform}\n` +
            `Processzor: ${data.environment.processor}\n` +
            `Módszer: ${data.methodology}`;

        benchResults.hidden = false;
        benchStatus.textContent = "A mérés sikeresen befejeződött.";

    } catch (error) {
        benchStatus.textContent = error.message;
    } finally {
        benchButton.disabled = false;
    }
});

benchCsvButton?.addEventListener("click", () => {
    if (!lastBenchmark) return;

    const data = lastBenchmark;
    const rows = [
        ["Algoritmus", data.algorithm],
        ["Memória (KiB)", data.parameters.memory_kib],
        ["Memória (MiB)", data.parameters.memory_mib],
        ["Iterációk", data.parameters.time_cost],
        ["Párhuzamosság", data.parameters.parallelism],
        ["Mérések száma", data.parameters.runs],
        [],
        ["Statisztika", "Idő (ms)"],
        ...Object.entries(data.statistics_ms),
        [],
        ["Futás", "Idő (ms)"],
        ...data.measurements_ms.map((value, index) => [
            index + 1, value
        ]),
        [],
        ["Python-verzió", data.environment.python_version],
        ["Platform", data.environment.platform],
        ["Processzor", data.environment.processor],
        ["Módszertan", data.methodology]
    ];

    const csv = rows.map(row =>
        row.map(value => {
            const text = String(value ?? "");
            return `"${text.replace(/"/g, '""')}"`;
        }).join(";")
    ).join("\r\n");

    // UTF-8 BOM az Excelben való helyesebb megjelenítéshez.
    const blob = new Blob(["\uFEFF", csv], {
        type: "text/csv;charset=utf-8;"
    });

    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "securelab_benchmark.csv";
    link.click();
    URL.revokeObjectURL(url);
});


const simulationButton = $("simulationButton");

$("toggleSimulationPassword")?.addEventListener("click", () => {
    const input = $("simulationPassword");
    if (!input) return;

    input.type = input.type === "password" ? "text" : "password";
});

function renderSimulationResult(prefix, result) {
    const found = result.found;

    $(`simulation${prefix}Badge`).textContent =
        found ? "Találat" : "Nincs találat";

    $(`simulation${prefix}Badge`).className =
        found ? "tag tag-green" : "tag";

    $(`simulation${prefix}Attempts`).textContent =
        result.attempts;

    $(`simulation${prefix}Time`).textContent =
        `${result.elapsed_ms} ms`;

    $(`simulation${prefix}Detail`).textContent =
        found
            ? "A tesztjelszó szerepelt a rögzített jelöltlistában."
            : "A tesztjelszó nem szerepelt a vizsgált jelöltek között.";
}

const crackButton = document.getElementById("crackButton");

if (crackButton) {
  crackButton.addEventListener("click", async () => {
    const password = document.getElementById("crackInput").value;
    const status = document.getElementById("crackStatus");
    const results = document.getElementById("crackResults");

    if (!password) {
      status.textContent = "Először adj meg egy tesztjelszót.";
      results.hidden = true;
      return;
    }

    crackButton.disabled = true;
    status.textContent = "A teszt fut...";
    results.hidden = true;

    try {
      const response = await fetch("/api/crack-simulation", {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({ password })
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || "A szimuláció sikertelen.");
      }

      function formatResult(result) {
        const outcome = result.found
          ? `Találat: ${result.candidate}`
          : "Nem található a tesztlistában.";

        return [
          outcome,
          `Próbálkozások: ${result.attempts}`,
          `Ellenőrzési idő: ${Number(result.elapsed_ms).toFixed(3)} ms`
        ].join("\n");
      }

      document.getElementById("crackShaResult").textContent =
        formatResult(data.sha256);

      document.getElementById("crackArgonResult").textContent =
        formatResult(data.argon2id);

      status.textContent =
        `A teszt ${data.candidate_count} előre megadott jelöltet használ.`;

      results.hidden = false;
    } catch (error) {
      status.textContent = error.message || "Hiba történt a teszt során.";
    } finally {
      crackButton.disabled = false;
    }
  });
}