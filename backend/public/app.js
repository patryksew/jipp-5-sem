const AUTO_REFRESH_MS = 5000;

const leaderboardBody = document.getElementById("leaderboard-body");
const refreshButton = document.getElementById("refresh-btn");
const limitSelect = document.getElementById("limit-select");
const autoRefreshCheckbox = document.getElementById("auto-refresh");
const errorBanner = document.getElementById("error-banner");

const scoreForm = document.getElementById("score-form");
const playerIdInput = document.getElementById("player-id");
const playerScoreInput = document.getElementById("player-score");
const submitButton = document.getElementById("submit-btn");
const formFeedback = document.getElementById("form-feedback");

const dateFormatter = new Intl.DateTimeFormat("pl-PL", {
  dateStyle: "short",
  timeStyle: "medium",
});

let refreshTimerId = null;
let inFlight = false;

function showError(message) {
  errorBanner.textContent = message;
  errorBanner.classList.add("visible");
}

function clearError() {
  errorBanner.textContent = "";
  errorBanner.classList.remove("visible");
}

function setFormFeedback(message, isError = false) {
  formFeedback.textContent = message;
  formFeedback.className = isError ? "form-feedback error" : "form-feedback";
}

function formatTimestamp(isoString) {
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) {
    return isoString;
  }
  return dateFormatter.format(date);
}

function renderEmptyRow(message) {
  leaderboardBody.replaceChildren();
  const row = document.createElement("tr");
  row.className = "empty-row";
  const cell = document.createElement("td");
  cell.colSpan = 4;
  cell.textContent = message;
  row.appendChild(cell);
  leaderboardBody.appendChild(row);
}

function renderLeaderboard(entries) {
  if (!Array.isArray(entries) || entries.length === 0) {
    renderEmptyRow("Brak zapisanych wyników.");
    return;
  }

  const fragment = document.createDocumentFragment();
  for (const entry of entries) {
    const row = document.createElement("tr");

    const rankCell = document.createElement("td");
    rankCell.className = entry.rank <= 3 ? `rank rank-${entry.rank}` : "rank";
    rankCell.textContent = `#${entry.rank}`;

    const playerCell = document.createElement("td");
    playerCell.className = "player";
    playerCell.textContent = entry.player_id;

    const scoreCell = document.createElement("td");
    scoreCell.className = "score";
    scoreCell.textContent = String(entry.score);

    const timeCell = document.createElement("td");
    timeCell.className = "timestamp";
    timeCell.textContent = formatTimestamp(entry.timestamp);
    timeCell.title = entry.timestamp;

    row.append(rankCell, playerCell, scoreCell, timeCell);
    fragment.appendChild(row);
  }

  leaderboardBody.replaceChildren(fragment);
}

async function fetchLeaderboard() {
  if (inFlight) {
    return;
  }

  inFlight = true;
  refreshButton.disabled = true;
  const limit = Number.parseInt(limitSelect.value, 10) || 10;

  try {
    const response = await fetch(`/api/leaderboard?limit=${encodeURIComponent(limit)}`, {
      headers: { Accept: "application/json" },
    });
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }

    const entries = await response.json();
    renderLeaderboard(entries);
    clearError();
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Nieznany błąd";
    showError(`Nie udało się pobrać rankingu (${reason}).`);
  } finally {
    inFlight = false;
    refreshButton.disabled = false;
  }
}

async function handleScoreSubmit(event) {
  event.preventDefault();
  const id = playerIdInput.value.trim();
  const rawScore = playerScoreInput.value.trim();
  const wynik = Number(rawScore);

  if (!id) {
    setFormFeedback("Podaj ID gracza.", true);
    return;
  }
  if (!rawScore || !Number.isInteger(wynik) || wynik < 0) {
    setFormFeedback("Wynik musi być liczbą całkowitą >= 0.", true);
    return;
  }

  submitButton.disabled = true;
  setFormFeedback("Zapisywanie...");

  try {
    const response = await fetch("/api/scores", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
      },
      body: JSON.stringify({ id, wynik }),
    });
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }

    scoreForm.reset();
    setFormFeedback(`Dodano wynik dla ${id}.`);
    await fetchLeaderboard();
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Nieznany błąd";
    setFormFeedback(`Nie udało się zapisać wyniku (${reason}).`, true);
  } finally {
    submitButton.disabled = false;
  }
}

function syncAutoRefresh() {
  if (refreshTimerId !== null) {
    clearInterval(refreshTimerId);
    refreshTimerId = null;
  }

  if (autoRefreshCheckbox.checked) {
    refreshTimerId = setInterval(fetchLeaderboard, AUTO_REFRESH_MS);
  }
}

scoreForm.addEventListener("submit", handleScoreSubmit);
refreshButton.addEventListener("click", fetchLeaderboard);
limitSelect.addEventListener("change", fetchLeaderboard);
autoRefreshCheckbox.addEventListener("change", syncAutoRefresh);

syncAutoRefresh();
fetchLeaderboard();
