(function () {
  "use strict";

  var state = { lang: "en" };

  /* ---------------------------------------------------------------- *
   * Language toggle
   * ---------------------------------------------------------------- */
  function applyLanguage(lang) {
    state.lang = lang;
    document.body.classList.toggle("lang-hi", lang === "hi");
    document.getElementById("htmlRoot").setAttribute("lang", lang);

    document.querySelectorAll("[data-en]").forEach(function (el) {
      var text = lang === "hi" ? el.getAttribute("data-hi") : el.getAttribute("data-en");
      if (text !== null) el.textContent = text;
    });

    document.querySelectorAll("[data-en-ph]").forEach(function (el) {
      var text = lang === "hi" ? el.getAttribute("data-hi-ph") : el.getAttribute("data-en-ph");
      if (text !== null) el.setAttribute("placeholder", text);
    });
  }

  document.getElementById("langToggle").addEventListener("click", function () {
    applyLanguage(state.lang === "en" ? "hi" : "en");
  });

  /* ---------------------------------------------------------------- *
   * Tabs
   * ---------------------------------------------------------------- */
  var tabButtons = Array.prototype.slice.call(document.querySelectorAll(".tab-btn"));
  var panels = {
    price: document.getElementById("price-panel"),
    pest: document.getElementById("pest-panel"),
  };

  function activateTab(name) {
    tabButtons.forEach(function (btn) {
      var isActive = btn.getAttribute("data-tab") === name;
      btn.classList.toggle("active", isActive);
      btn.setAttribute("aria-selected", isActive ? "true" : "false");
    });
    Object.keys(panels).forEach(function (key) {
      panels[key].classList.toggle("active", key === name);
    });
  }

  tabButtons.forEach(function (btn) {
    btn.addEventListener("click", function () {
      activateTab(btn.getAttribute("data-tab"));
    });
  });

  /* ---------------------------------------------------------------- *
   * Helpers
   * ---------------------------------------------------------------- */
  function setLoading(form, loading) {
    var btn = form.querySelector(".btn-primary");
    var spinner = form.querySelector(".btn-spinner");
    var label = form.querySelector(".btn-label");
    btn.disabled = loading;
    spinner.hidden = !loading;
    label.style.opacity = loading ? "0.7" : "1";
  }

  function clearResults(container) {
    container.innerHTML = "";
  }

  function renderError(container, message) {
    clearResults(container);
    var div = document.createElement("div");
    div.className = "error-card";
    div.textContent = message;
    container.appendChild(div);
  }

  async function postJSON(url, payload) {
    var res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    var data = await res.json().catch(function () { return {}; });
    if (!res.ok || data.success === false) {
      var msg = data.error || (state.lang === "hi" ? "कुछ गलत हो गया।" : "Something went wrong.");
      throw new Error(msg);
    }
    return data;
  }

  /* ---------------------------------------------------------------- *
   * Price flow
   * ---------------------------------------------------------------- */
  var priceForm = document.getElementById("price-form");
  var priceResults = document.getElementById("price-results");

  priceForm.addEventListener("submit", async function (e) {
    e.preventDefault();
    var crop = document.getElementById("crop").value.trim();
    var stateVal = document.getElementById("state").value.trim();
    var district = document.getElementById("district").value.trim();

    if (!crop || !stateVal) return;

    setLoading(priceForm, true);
    clearResults(priceResults);

    try {
      var data = await postJSON("/api/price", {
        crop: crop,
        state: stateVal,
        district: district || undefined,
        lang: state.lang,
      });
      renderPriceResults(data);
    } catch (err) {
      renderError(priceResults, err.message);
    } finally {
      setLoading(priceForm, false);
    }
  });

  function renderPriceResults(data) {
    clearResults(priceResults);

    if (data.used_mock) {
      var notice = document.createElement("div");
      notice.className = "notice";
      notice.textContent = state.lang === "hi"
        ? "⚠️ लाइव डेटा उपलब्ध नहीं था — ये उदाहरण के भाव हैं।"
        : "⚠️ Live data wasn't available — showing sample prices.";
      priceResults.appendChild(notice);
    }

    if (!data.results || data.results.length === 0) {
      var empty = document.createElement("div");
      empty.className = "empty-hint";
      empty.textContent = state.lang === "hi"
        ? "इस फसल/राज्य के लिए कोई भाव नहीं मिला। अंग्रेज़ी नाम आज़माएं (जैसे Wheat, Punjab)।"
        : "No prices found. Try the English name (e.g. Wheat, Punjab).";
      priceResults.appendChild(empty);
      return;
    }

    data.results.forEach(function (r, i) {
      var card = document.createElement("div");
      card.className = "result-card" + (i === 0 ? " rank-1" : "");
      card.style.animationDelay = (i * 90) + "ms";

      var row = document.createElement("div");
      row.className = "price-row";

      var marketDiv = document.createElement("div");
      marketDiv.className = "price-market";
      var nameDiv = document.createElement("div");
      nameDiv.className = "name";
      nameDiv.textContent = r.market;
      if (i === 0) {
        var badge = document.createElement("span");
        badge.className = "badge-best";
        badge.textContent = state.lang === "hi" ? "सर्वश्रेष्ठ" : "Best";
        nameDiv.appendChild(badge);
      }
      var locDiv = document.createElement("div");
      locDiv.className = "loc";
      locDiv.textContent = [r.district, r.state].filter(Boolean).join(", ");

      marketDiv.appendChild(nameDiv);
      marketDiv.appendChild(locDiv);

      var valueDiv = document.createElement("div");
      valueDiv.className = "price-value";
      var modal = document.createElement("div");
      modal.className = "modal";
      modal.textContent = "₹" + Math.round(r.modal_price) + " / qtl";
      var range = document.createElement("div");
      range.className = "range";
      range.textContent = (state.lang === "hi" ? "न्यूनतम " : "min ") + "₹" + Math.round(r.min_price) +
        (state.lang === "hi" ? " / अधिकतम " : " / max ") + "₹" + Math.round(r.max_price);

      valueDiv.appendChild(modal);
      valueDiv.appendChild(range);

      row.appendChild(marketDiv);
      row.appendChild(valueDiv);
      card.appendChild(row);
      priceResults.appendChild(card);
    });
  }

  /* ---------------------------------------------------------------- *
   * Pest flow
   * ---------------------------------------------------------------- */
  var pestForm = document.getElementById("pest-form");
  var pestResults = document.getElementById("pest-results");

  pestForm.addEventListener("submit", async function (e) {
    e.preventDefault();
    var description = document.getElementById("pest-description").value.trim();
    if (!description) return;

    setLoading(pestForm, true);
    clearResults(pestResults);

    try {
      var data = await postJSON("/api/pest", {
        description: description,
        lang: state.lang,
      });
      renderPestResult(data);
    } catch (err) {
      renderError(pestResults, err.message);
    } finally {
      setLoading(pestForm, false);
    }
  });

  function renderPestResult(data) {
    clearResults(pestResults);
    var card = document.createElement("div");
    card.className = "result-card remedy-card";
    var icon = document.createElement("span");
    icon.className = "remedy-icon";
    icon.textContent = "🌱";
    var text = document.createElement("div");
    text.textContent = data.reply;
    card.appendChild(icon);
    card.appendChild(text);
    pestResults.appendChild(card);
  }

  /* ---------------------------------------------------------------- *
   * Init
   * ---------------------------------------------------------------- */
  applyLanguage("en");
})();
