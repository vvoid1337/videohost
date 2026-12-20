(() => {
  "use strict";

  const TOKEN_KEY = "kinopotok_token";

  const STATUS_META = {
    active: { label: "Активно", short: "Активно", cls: "status-active" },
    age_restricted: { label: "18+", short: "18+", cls: "status-age_restricted" },
    hidden: { label: "Скрыто", short: "Скрыто", cls: "status-hidden" },
    blocked: { label: "Заблокировано", short: "Блок", cls: "status-blocked" },
  };

  const ROLE_META = {
    admin: { label: "Администратор", short: "Админ" },
    user: { label: "Пользователь", short: "Автор" },
    guest: { label: "Гость", short: "Гость" },
  };

  const RESTRICTION_PRESETS = [
    { label: "Авторские права", text: "Нарушение авторских прав: защищённая фонограмма или видеоряд." },
    { label: "Контент 18+", text: "Контент 18+: напряжённые сцены, не предназначенные для несовершеннолетних." },
    { label: "Проверка модератором", text: "Временно скрыто для дополнительной проверки модератором." },
    { label: "Правила сообщества", text: "Нарушение правил сообщества платформы." },
  ];

  const state = {
    user: null,
    token: localStorage.getItem(TOKEN_KEY) || null,
    meta: {
      categories: ["Технологии", "Путешествия", "Кино", "Музыка", "Игры", "Образование", "Развлечения", "Спорт"],
      allowed_extensions: [".mov", ".mp4", ".webm"],
      max_upload_mb: 150,
    },
    homeFilter: { search: "", category: "Все", sort: "newest" },
    adminState: { tab: "videos", search: "", status: "all", category: "Все", sort: "newest" },
    viewRegisteredFor: null,
    ageConfirmedFor: new Set(),
    confirmResolver: null,
  };

  // svg-иконки
  const ICONS = {
    upload: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>`,
    uploadLg: `<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>`,
    video: `<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"><rect x="2.5" y="5.5" width="14" height="13" rx="2"/><polygon points="21.5 7.5 16.5 12 21.5 16.5 21.5 7.5"/></svg>`,
    shield: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linejoin="round"><path d="M12 21.5s7.5-3.8 7.5-9.5V5.5L12 2.5 4.5 5.5V12c0 5.7 7.5 9.5 7.5 9.5z"/></svg>`,
    like: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M14 9V5a3 3 0 0 0-3-3l-4 9v11h11.28a2 2 0 0 0 2-1.7l1.38-9a2 2 0 0 0-2-2.3H14z"/><path d="M7 22H4a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2h3"/></svg>`,
    dislike: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M10 15v4a3 3 0 0 0 3 3l4-9V2H5.72a2 2 0 0 0-2 1.7l-1.38 9a2 2 0 0 0 2 2.3H10z"/><path d="M17 2h2.67A2.31 2.31 0 0 1 22 4v7a2.31 2.31 0 0 1-2.33 2H17"/></svg>`,
    search: `<svg class="search-icon" viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>`,
    trash: `<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6M14 11v6"/></svg>`,
    logout: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/></svg>`,
    lock: `<svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>`,
    eye: `<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.75"><path d="M1.5 12s3.8-6.5 10.5-6.5S22.5 12 22.5 12s-3.8 6.5-10.5 6.5S1.5 12 1.5 12z"/><circle cx="12" cy="12" r="2.8"/></svg>`,
    comment: `<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>`,
  };

  // утилиты
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function pluralRu(n, one, few, many) {
    const abs = Math.abs(Math.trunc(Number(n) || 0)) % 100;
    const last = abs % 10;
    if (abs >= 11 && abs <= 19) return many;
    if (last === 1) return one;
    if (last >= 2 && last <= 4) return few;
    return many;
  }

  function formatDuration(sec) {
    const total = Math.max(0, Math.round(Number(sec) || 0));
    const h = Math.floor(total / 3600);
    const m = Math.floor((total % 3600) / 60);
    const s = total % 60;
    if (h > 0) return `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
    return `${m}:${String(s).padStart(2, "0")}`;
  }

  function formatNumber(n) {
    const num = Number(n) || 0;
    if (num >= 1_000_000) return (num / 1_000_000).toFixed(1).replace(".0", "").replace(".", ",") + " млн";
    if (num >= 10_000) return Math.round(num / 1000) + " тыс.";
    return num.toLocaleString("ru-RU");
  }

  function formatViews(n) {
    const num = Number(n) || 0;
    if (num >= 10_000) return `${formatNumber(num)} просмотров`;
    return `${formatNumber(num)} ${pluralRu(num, "просмотр", "просмотра", "просмотров")}`;
  }

  function formatBytes(bytes) {
    const b = Number(bytes) || 0;
    if (b < 1024) return `${b} Б`;
    if (b < 1024 * 1024) return `${(b / 1024).toFixed(1).replace(".", ",")} КБ`;
    return `${(b / (1024 * 1024)).toFixed(1).replace(".", ",")} МБ`;
  }

  function formatDate(iso) {
    if (!iso) return "—";
    try {
      const d = new Date(iso);
      return d.toLocaleDateString("ru-RU", {
        day: "numeric",
        month: "short",
        year: "numeric",
      }).replace(" г.", "");
    } catch {
      return iso;
    }
  }

  function formatDateTime(iso) {
    if (!iso) return "—";
    try {
      const d = new Date(iso);
      return d.toLocaleString("ru-RU", {
        day: "2-digit",
        month: "2-digit",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      });
    } catch {
      return iso;
    }
  }

  function initials(name) {
    const parts = String(name || "?").trim().split(/\s+/);
    if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase();
    return parts[0].slice(0, 2).toUpperCase();
  }

  function avatarToneClass(name, role) {
    if (role === "admin") return "av-admin";
    const s = String(name || "");
    let hash = 0;
    for (let i = 0; i < s.length; i++) hash = (hash * 31 + s.charCodeAt(i)) >>> 0;
    return `av-${hash % 6}`;
  }

  function avatarHtml(name, role, size = "") {
    const sz = size ? `avatar-${size}` : "";
    return `<div class="avatar ${sz} ${avatarToneClass(name, role)}" aria-hidden="true">${escapeHtml(initials(name))}</div>`;
  }

  function statusTag(status) {
    const meta = STATUS_META[status] || STATUS_META.active;
    return `<span class="status-tag ${meta.cls}"><span class="status-dot"></span>${escapeHtml(meta.label)}</span>`;
  }

  function roleTag(role, showUser = false) {
    if (role === "admin") return `<span class="role-tag role-tag-admin">Админ</span>`;
    if (showUser) return `<span class="role-tag role-tag-user">${escapeHtml((ROLE_META[role] || ROLE_META.user).label)}</span>`;
    return "";
  }

  function thumbStatusBadge(status) {
    if (status === "age_restricted") return `<span class="thumb-badge thumb-badge-age">18+</span>`;
    if (status === "blocked") return `<span class="thumb-badge thumb-badge-blocked">Заблокировано</span>`;
    if (status === "hidden") return `<span class="thumb-badge thumb-badge-hidden">Скрыто</span>`;
    return "";
  }

  function toast(message, type = "info") {
    const container = $("#toastContainer");
    const el = document.createElement("div");
    el.className = `toast toast-${type}`;
    el.textContent = message;
    container.appendChild(el);
    setTimeout(() => {
      el.style.opacity = "0";
      el.style.transition = "opacity 0.2s";
      setTimeout(() => el.remove(), 220);
    }, 3200);
  }

  async function api(path, options = {}) {
    const headers = { ...(options.headers || {}) };
    if (state.token) headers["Authorization"] = `Bearer ${state.token}`;
    if (options.json !== undefined) {
      headers["Content-Type"] = "application/json";
    }
    const resp = await fetch(path, {
      method: options.method || "GET",
      headers,
      body: options.json !== undefined ? JSON.stringify(options.json) : options.body,
      credentials: "same-origin",
    });

    if (resp.status === 204) return null;
    let data = null;
    const contentType = resp.headers.get("content-type") || "";
    if (contentType.includes("application/json")) {
      data = await resp.json().catch(() => null);
    } else {
      data = await resp.text().catch(() => null);
    }
    if (!resp.ok) {
      const detail = (data && data.detail) ? data.detail : `Ошибка запроса (${resp.status})`;
      const err = new Error(Array.isArray(detail) ? detail.map((d) => d.msg).join(", ") : String(detail));
      err.status = resp.status;
      throw err;
    }
    return data;
  }

  function setSession(user, token) {
    state.user = user;
    if (token) {
      state.token = token;
      localStorage.setItem(TOKEN_KEY, token);
    } else if (user === null) {
      state.token = null;
      localStorage.removeItem(TOKEN_KEY);
    }
    renderChrome();
  }

  // модалки
  function openModal(id) {
    $(`#${id}`).classList.remove("hidden");
  }

  function closeModal(id) {
    $(`#${id}`).classList.add("hidden");
    if (id === "confirmModal" && state.confirmResolver) {
      state.confirmResolver(false);
      state.confirmResolver = null;
    }
  }

  function askConfirm(title, message, okLabel = "Подтвердить") {
    $("#confirmModalTitle").textContent = title;
    $("#confirmModalMessage").textContent = message;
    $("#confirmModalOk").textContent = okLabel;
    openModal("confirmModal");
    return new Promise((resolve) => {
      state.confirmResolver = resolve;
    });
  }

  // окно входа/регистрации
  function openAuthModal(tab = "login") {
    $$(".auth-tab").forEach((btn) => btn.classList.toggle("active", btn.dataset.authTab === tab));
    $("#authModalTitle").textContent = tab === "login" ? "Вход" : "Регистрация";
    const body = $("#authModalBody");

    if (tab === "login") {
      body.innerHTML = `
        <form id="loginForm">
          <div class="form-group">
            <label class="form-label" for="loginUsername">Логин или email</label>
            <input class="input" id="loginUsername" type="text" name="username" placeholder="alex" autocomplete="username" required />
          </div>
          <div class="form-group">
            <label class="form-label" for="loginPassword">Пароль</label>
            <input class="input" id="loginPassword" type="password" name="password" placeholder="Введите пароль" autocomplete="current-password" required />
          </div>
          <div id="authFormError" class="form-error hidden"></div>
          <button type="submit" class="btn btn-primary btn-block" style="margin-top:8px;">Войти</button>
        </form>
        <div class="demo-accounts">
          <div class="demo-accounts-title">Демо-доступ</div>
          <div class="demo-btns">
            <button type="button" class="demo-pill" data-demo-user="admin" data-demo-pass="admin123">
              <strong>Админ</strong>
              <span>@admin</span>
            </button>
            <button type="button" class="demo-pill" data-demo-user="alex" data-demo-pass="user123">
              <strong>Алексей</strong>
              <span>@alex</span>
            </button>
            <button type="button" class="demo-pill" data-demo-user="maria" data-demo-pass="user123">
              <strong>Мария</strong>
              <span>@maria</span>
            </button>
          </div>
        </div>
      `;

      $$("[data-demo-user]", body).forEach((btn) => {
        btn.addEventListener("click", () => {
          const form = $("#loginForm");
          form.username.value = btn.dataset.demoUser;
          form.password.value = btn.dataset.demoPass;
          form.requestSubmit();
        });
      });

      $("#loginForm").addEventListener("submit", async (e) => {
        e.preventDefault();
        const errBox = $("#authFormError");
        errBox.classList.add("hidden");
        const fd = new FormData(e.target);
        try {
          const res = await api("/api/auth/login", {
            method: "POST",
            json: {
              username: String(fd.get("username") || "").trim(),
              password: String(fd.get("password") || ""),
            },
          });
          setSession(res.user, res.token);
          closeModal("authModal");
          toast(`Вход выполнен: ${res.user.display_name}`, "success");
          handleRoute();
        } catch (err) {
          errBox.textContent = err.message;
          errBox.classList.remove("hidden");
        }
      });
    } else {
      body.innerHTML = `
        <form id="registerForm">
          <div class="form-group">
            <label class="form-label" for="regName">Имя</label>
            <input class="input" id="regName" type="text" name="display_name" placeholder="Иван Петров" minlength="2" maxlength="60" required />
          </div>
          <div class="form-group">
            <label class="form-label" for="regUsername">Логин</label>
            <input class="input" id="regUsername" type="text" name="username" placeholder="ivan_petrov" minlength="3" maxlength="32" autocomplete="username" required />
          </div>
          <div class="form-group">
            <label class="form-label" for="regEmail">Email</label>
            <input class="input" id="regEmail" type="email" name="email" placeholder="ivan@example.com" autocomplete="email" required />
          </div>
          <div class="form-group">
            <label class="form-label" for="regPassword">Пароль (от 6 символов)</label>
            <input class="input" id="regPassword" type="password" name="password" placeholder="Минимум 6 символов" minlength="6" autocomplete="new-password" required />
          </div>
          <div id="authFormError" class="form-error hidden"></div>
          <button type="submit" class="btn btn-primary btn-block" style="margin-top:8px;">Создать аккаунт</button>
        </form>
      `;

      $("#registerForm").addEventListener("submit", async (e) => {
        e.preventDefault();
        const errBox = $("#authFormError");
        errBox.classList.add("hidden");
        const fd = new FormData(e.target);
        try {
          const res = await api("/api/auth/register", {
            method: "POST",
            json: {
              display_name: String(fd.get("display_name") || "").trim(),
              username: String(fd.get("username") || "").trim(),
              email: String(fd.get("email") || "").trim(),
              password: String(fd.get("password") || ""),
            },
          });
          setSession(res.user, res.token);
          closeModal("authModal");
          toast(`Аккаунт создан: ${res.user.display_name}`, "success");
          handleRoute();
        } catch (err) {
          errBox.textContent = err.message;
          errBox.classList.remove("hidden");
        }
      });
    }

    openModal("authModal");
    setTimeout(() => {
      const firstInput = $("input", body);
      if (firstInput) firstInput.focus();
    }, 30);
  }

  // окно ограничений (админ)
  function openRestrictionModal(video, onUpdated) {
    $("#restrictionModalTitle").textContent = "Статус видеоролика";
    const body = $("#restrictionModalBody");
    const currentStatus = video.status || "active";
    const currentReason = video.restriction_reason || "";

    const opts = [
      { value: "active", title: "Активно", desc: "Доступно всем в каталоге", dot: "var(--ok)" },
      { value: "age_restricted", title: "18+", desc: "Экран подтверждения возраста", dot: "var(--warn)" },
      { value: "hidden", title: "Скрыто", desc: "Видно только автору и админу", dot: "var(--text-muted)" },
      { value: "blocked", title: "Заблокировано", desc: "Воспроизведение запрещено", dot: "var(--danger)" },
    ];

    body.innerHTML = `
      <div class="target-summary">
        <div class="target-summary-title">${escapeHtml(video.title)}</div>
        <div class="target-summary-meta">
          <span>${escapeHtml(video.author_display_name)}</span>
          <span>·</span>
          <span>${statusTag(currentStatus)}</span>
        </div>
      </div>
      <form id="restrictionForm">
        <div class="status-options">
          ${opts.map((o) => `
            <label class="status-option ${currentStatus === o.value ? `selected-${o.value}` : ""}" data-status-card="${o.value}">
              <input type="radio" name="status" value="${o.value}" ${currentStatus === o.value ? "checked" : ""} />
              <div class="status-option-head">
                <span class="status-dot" style="background:${o.dot};"></span>
                <span>${o.title}</span>
              </div>
              <span class="status-option-desc">${o.desc}</span>
            </label>
          `).join("")}
        </div>
        <div class="form-group" id="reasonFieldGroup">
          <label class="form-label" for="restrictionReasonInput">Причина ограничения</label>
          <div class="preset-chips">
            ${RESTRICTION_PRESETS.map((p, idx) => `<button type="button" class="preset-chip" data-preset="${idx}">${escapeHtml(p.label)}</button>`).join("")}
          </div>
          <textarea class="textarea" name="restriction_reason" id="restrictionReasonInput" placeholder="Опишите причину ограничения…">${escapeHtml(currentReason)}</textarea>
        </div>
        <div id="restrictionFormError" class="form-error hidden"></div>
        <div class="modal-actions">
          <button type="button" class="btn btn-ghost" data-close-modal="restrictionModal">Отмена</button>
          <button type="submit" class="btn btn-primary">Сохранить</button>
        </div>
      </form>
    `;

    const syncSelected = () => {
      const val = ($('input[name="status"]:checked', body) || {}).value || "active";
      $$("[data-status-card]", body).forEach((card) => {
        card.className = "status-option" + (card.dataset.statusCard === val ? ` selected-${val}` : "");
      });
      $("#reasonFieldGroup", body).classList.toggle("hidden", val === "active");
    };
    syncSelected();

    $$('input[name="status"]', body).forEach((r) => r.addEventListener("change", syncSelected));
    $$("[data-preset]", body).forEach((btn) => {
      btn.addEventListener("click", () => {
        $("#restrictionReasonInput", body).value = RESTRICTION_PRESETS[Number(btn.dataset.preset)].text;
      });
    });

    $("#restrictionForm", body).addEventListener("submit", async (e) => {
      e.preventDefault();
      const errBox = $("#restrictionFormError", body);
      errBox.classList.add("hidden");
      const status = ($('input[name="status"]:checked', body) || {}).value;
      const reason = $("#restrictionReasonInput", body).value.trim();

      if (status !== "active" && !reason) {
        errBox.textContent = "Укажите причину для выбранного статуса.";
        errBox.classList.remove("hidden");
        return;
      }

      try {
        const updated = await api(`/api/admin/videos/${video.id}/restriction`, {
          method: "PATCH",
          json: { status, restriction_reason: status === "active" ? null : reason },
        });
        closeModal("restrictionModal");
        toast(
          status === "active"
            ? "Ограничения сняты"
            : `Статус обновлён: ${STATUS_META[status].label}`,
          "success"
        );
        if (onUpdated) onUpdated(updated);
      } catch (err) {
        errBox.textContent = err.message;
        errBox.classList.remove("hidden");
      }
    });

    openModal("restrictionModal");
  }

  // верхняя панель
  function renderChrome() {
    const hash = location.hash || "#/";
    const user = state.user;
    const role = user ? user.role : "guest";
    const isActive = (prefix) => (prefix === "#/" ? hash === "#/" || hash === "" || hash === "#" : hash.startsWith(prefix));

    const navItems = [
      { href: "#/", label: "Каталог", active: isActive("#/") },
    ];
    if (user) {
      navItems.push({ href: "#/my-videos", label: "Мои видео", active: isActive("#/my-videos") });
    }
    if (role === "admin") {
      navItems.push({ href: "#/admin", label: "Модерация", active: isActive("#/admin"), dot: true });
    }

    $("#topNav").innerHTML = navItems.map((item) => `
      <a href="${item.href}" class="top-nav-link ${item.active ? "active" : ""}">
        ${item.dot ? `<span class="nav-dot" aria-hidden="true"></span>` : ""}
        <span>${item.label}</span>
      </a>
    `).join("");

    const mobileItems = user
      ? [...navItems, { href: "#/upload", label: "Загрузить видео", active: isActive("#/upload") }]
      : navItems;
    $("#mobileNavList").innerHTML = mobileItems.map((item) => `
      <a href="${item.href}" class="mobile-nav-link ${item.active ? "active" : ""}">
        <span>${item.label}</span>
        ${item.dot ? `<span class="nav-dot" aria-hidden="true"></span>` : ""}
      </a>
    `).join("");

    // Topbar right
    const actions = $("#topbarActions");
    if (user) {
      const onUpload = isActive("#/upload");
      actions.innerHTML = `
        ${onUpload ? "" : `
          <a href="#/upload" class="btn btn-secondary btn-sm btn-topbar-upload" title="Загрузить видео">
            ${ICONS.upload}<span class="topbar-upload-text">Загрузить</span>
          </a>
        `}
        <a href="#/my-videos" class="user-control" title="${escapeHtml(user.display_name)}">
          ${avatarHtml(user.display_name, user.role, "xs")}
          <span class="user-name-label">${escapeHtml(user.display_name)}</span>
        </a>
        <button class="icon-btn" id="logoutBtn" type="button" title="Выйти" aria-label="Выйти">${ICONS.logout}</button>
      `;
      $("#logoutBtn").addEventListener("click", handleLogout);
    } else {
      actions.innerHTML = `
        <button class="btn btn-ghost btn-sm" id="headerLoginBtn" type="button">Войти</button>
        <button class="btn btn-primary btn-sm" id="headerRegisterBtn" type="button">Регистрация</button>
      `;
      $("#headerLoginBtn").addEventListener("click", () => openAuthModal("login"));
      $("#headerRegisterBtn").addEventListener("click", () => openAuthModal("register"));
    }

    // Close mobile drawer on route change
    $("#mobileNavDrawer").classList.add("hidden");
  }

  async function handleLogout() {
    try {
      await api("/api/auth/logout", { method: "POST" });
    } catch {
      // ignore
    }
    setSession(null, null);
    toast("Вы вышли из аккаунта", "info");
    if (location.hash.startsWith("#/admin") || location.hash.startsWith("#/my-videos")) {
      location.hash = "#/";
    } else {
      handleRoute();
    }
  }

  // карточка видео
  function videoCardHtml(v) {
    return `
      <article class="video-card" data-watch-id="${v.id}">
        <div class="thumb-wrap">
          ${v.thumbnail_url
            ? `<img src="${escapeHtml(v.thumbnail_url)}" alt="${escapeHtml(v.title)}" loading="lazy" />`
            : `<div class="thumb-placeholder">${ICONS.video}</div>`}
          <div class="thumb-badge-top">${thumbStatusBadge(v.status)}</div>
          <span class="thumb-duration">${formatDuration(v.duration)}</span>
        </div>
        <div class="video-card-body">
          ${avatarHtml(v.author_display_name, v.author_role, "sm")}
          <div class="video-card-info">
            <h3 class="video-card-title">${escapeHtml(v.title)}</h3>
            <div class="video-card-author">${escapeHtml(v.author_display_name)}</div>
            <div class="video-card-meta">${formatViews(v.views)} · ${formatDate(v.created_at)}</div>
          </div>
        </div>
      </article>
    `;
  }

  // экраны

  async function renderHomeView() {
    const main = $("#mainView");
    const categories = ["Все", ...state.meta.categories];
    const f = state.homeFilter;

    main.innerHTML = `
      <div class="filter-bar">
        <div class="chips-scroll" id="categoryChips" role="tablist" aria-label="Категории">
          ${categories.map((cat) => `<button class="chip ${f.category === cat ? "active" : ""}" type="button" data-cat="${escapeHtml(cat)}">${escapeHtml(cat)}</button>`).join("")}
        </div>
        <select class="select" id="homeSortSelect" aria-label="Сортировка">
          <option value="newest" ${f.sort === "newest" ? "selected" : ""}>Сначала новые</option>
          <option value="views" ${f.sort === "views" ? "selected" : ""}>По просмотрам</option>
          <option value="likes" ${f.sort === "likes" ? "selected" : ""}>По лайкам</option>
          <option value="title" ${f.sort === "title" ? "selected" : ""}>По названию</option>
        </select>
      </div>

      <div id="searchSummaryWrap"></div>
      <div id="catalogGridWrap"><div class="loader-wrap"><div class="spinner"></div></div></div>
    `;

    $$("[data-cat]", main).forEach((btn) => {
      btn.addEventListener("click", () => {
        state.homeFilter.category = btn.dataset.cat;
        $$("[data-cat]", main).forEach((b) => b.classList.toggle("active", b === btn));
        loadCatalog();
      });
    });

    $("#homeSortSelect").addEventListener("change", (e) => {
      state.homeFilter.sort = e.target.value;
      loadCatalog();
    });

    async function loadCatalog() {
      const wrap = $("#catalogGridWrap");
      const summary = $("#searchSummaryWrap");
      const params = new URLSearchParams();
      if (state.homeFilter.search) params.set("search", state.homeFilter.search);
      if (state.homeFilter.category && state.homeFilter.category !== "Все") params.set("category", state.homeFilter.category);
      params.set("sort", state.homeFilter.sort);

      try {
        const videos = await api(`/api/videos?${params.toString()}`);

        if (state.homeFilter.search) {
          summary.innerHTML = `
            <div class="search-summary">
              <span>Поиск: <strong>«${escapeHtml(state.homeFilter.search)}»</strong> · ${videos.length} ${pluralRu(videos.length, "видео", "видео", "видео")}</span>
              <button class="link-btn" type="button" id="clearSearchSummary">Сбросить</button>
            </div>
          `;
          $("#clearSearchSummary").addEventListener("click", () => {
            state.homeFilter.search = "";
            $("#globalSearchInput").value = "";
            $("#globalSearchClear").classList.add("hidden");
            loadCatalog();
          });
        } else {
          summary.innerHTML = "";
        }

        if (!videos.length) {
          wrap.innerHTML = `
            <div class="empty-state">
              <h3>Видео не найдены</h3>
              <p>Попробуйте изменить поисковый запрос или выбрать другую категорию.</p>
              <button class="btn btn-secondary" type="button" id="resetFiltersBtn">Сбросить фильтры</button>
            </div>
          `;
          $("#resetFiltersBtn").addEventListener("click", () => {
            state.homeFilter = { search: "", category: "Все", sort: "newest" };
            $("#globalSearchInput").value = "";
            $("#globalSearchClear").classList.add("hidden");
            renderHomeView();
          });
          return;
        }
        wrap.innerHTML = `<div class="video-grid">${videos.map(videoCardHtml).join("")}</div>`;
        $$("[data-watch-id]", wrap).forEach((card) => {
          card.addEventListener("click", () => {
            location.hash = `#/watch/${card.dataset.watchId}`;
          });
        });
      } catch (err) {
        wrap.innerHTML = `<div class="empty-state"><h3>Ошибка загрузки</h3><p>${escapeHtml(err.message)}</p></div>`;
      }
    }

    await loadCatalog();
  }

  async function renderWatchView(videoId) {
    const main = $("#mainView");
    main.innerHTML = `<div class="loader-wrap"><div class="spinner"></div></div>`;

    try {
      const [video, comments, relatedAll] = await Promise.all([
        api(`/api/videos/${videoId}`),
        api(`/api/videos/${videoId}/comments`),
        api("/api/videos?sort=views"),
      ]);

      const related = relatedAll.filter((item) => item.id !== video.id).slice(0, 8);
      const isAdmin = state.user && state.user.role === "admin";
      const needsAgeGate = video.status === "age_restricted" && !state.ageConfirmedFor.has(video.id);
      const blockedForUser = video.status === "blocked" && !video.can_play;

      const streamSrc = video.stream_url
        ? `${video.stream_url}${state.token ? `?t=${Date.now()}` : ""}`
        : "";
      const posterStyle = video.thumbnail_url
        ? `style="background-image:url('${escapeHtml(video.thumbnail_url)}')"`
        : "";

      main.innerHTML = `
        <div class="watch-layout">
          <div>
            ${isAdmin && video.status === "blocked" ? `
              <div class="admin-preview-banner">
                ${ICONS.shield}
                <span>Видео заблокировано для зрителей. Открыто в режиме администратора.</span>
              </div>
            ` : ""}

            <div class="player-stage" id="playerStage">
              ${blockedForUser ? `
                <div class="player-overlay overlay-blocked">
                  <div class="player-overlay-bg" ${posterStyle}></div>
                  <div class="overlay-mark">${ICONS.lock}</div>
                  <h3>Видео заблокировано</h3>
                  <p>${escapeHtml(video.restriction_reason || "Воспроизведение ограничено администратором платформы.")}</p>
                  <div class="overlay-actions">
                    <a href="#/" class="btn btn-secondary">К каталогу</a>
                  </div>
                </div>
              ` : `
                <video id="videoPlayer" controls playsinline preload="metadata" poster="${escapeHtml(video.thumbnail_url || "")}" src="${escapeHtml(streamSrc)}"></video>
                ${needsAgeGate ? `
                  <div class="player-overlay overlay-age" id="ageOverlay">
                    <div class="player-overlay-bg" ${posterStyle}></div>
                    <div class="overlay-mark">18+</div>
                    <h3>Возрастное ограничение</h3>
                    <p>${escapeHtml(video.restriction_reason || "Этот ролик предназначен для зрителей старше 18 лет.")}</p>
                    <div class="overlay-actions">
                      <button class="btn btn-primary" type="button" id="confirmAgeBtn">Мне есть 18</button>
                      <a href="#/" class="btn btn-secondary">Назад</a>
                    </div>
                  </div>
                ` : ""}
              `}
            </div>

            <div class="watch-header">
              <div class="watch-kicker">
                <span>${escapeHtml(video.category)}</span>
                ${video.status !== "active" ? `<span>·</span>${statusTag(video.status)}` : ""}
              </div>
              <h1 class="watch-title">${escapeHtml(video.title)}</h1>
            </div>

            <div class="watch-meta-bar">
              <div class="author-box">
                ${avatarHtml(video.author_display_name, video.author_role, "lg")}
                <div>
                  <div class="author-name">${escapeHtml(video.author_display_name)} ${roleTag(video.author_role)}</div>
                  <div class="author-handle">@${escapeHtml(video.author_username)}</div>
                </div>
              </div>

              <div class="watch-actions">
                <div class="reaction-group">
                  <button class="reaction-btn ${video.user_reaction === 1 ? "active-like" : ""}" type="button" id="likeBtn" title="Нравится">
                    ${ICONS.like} <span id="likeCount">${video.likes}</span>
                  </button>
                  <button class="reaction-btn ${video.user_reaction === -1 ? "active-dislike" : ""}" type="button" id="dislikeBtn" title="Не нравится">
                    ${ICONS.dislike} <span id="dislikeCount">${video.dislikes}</span>
                  </button>
                </div>
                ${isAdmin ? `<button class="btn btn-secondary btn-sm" type="button" id="watchRestrictBtn">${ICONS.shield}<span>Статус</span></button>` : ""}
                ${video.can_delete ? `<button class="btn btn-danger btn-sm" type="button" id="watchDeleteBtn" title="Удалить видео">${ICONS.trash}<span>Удалить</span></button>` : ""}
              </div>
            </div>

            <div class="desc-card">
              <div class="desc-stats">
                <span id="viewCountLabel">${formatViews(video.views)}</span>
                <span class="sep">·</span>
                <span>${formatDate(video.created_at)}</span>
                <span class="sep">·</span>
                <span>${formatDuration(video.duration)}</span>
                <span class="sep">·</span>
                <span>${formatBytes(video.file_size)}</span>
              </div>
              <p class="desc-text">${escapeHtml(video.description || "Описание отсутствует.")}</p>

              ${video.status !== "active" && video.restriction_reason ? `
                <div class="restriction-callout status-${escapeHtml(video.status)}">
                  <span><strong>${escapeHtml(STATUS_META[video.status].label)}:</strong> ${escapeHtml(video.restriction_reason)}</span>
                  ${video.restricted_at ? `<span class="restriction-callout-meta">${formatDateTime(video.restricted_at)}${video.restricted_by_name ? ` · ${escapeHtml(video.restricted_by_name)}` : ""}</span>` : ""}
                </div>
              ` : ""}
            </div>

            <section class="comments-section">
              <div class="comments-header">
                <h3>Комментарии</h3>
                <span class="comments-count" id="commentsCountBadge">${comments.length}</span>
              </div>

              ${state.user ? (
                video.status === "blocked" && !isAdmin
                  ? `<div class="comment-guest-box"><span>Комментирование заблокированного видео отключено.</span></div>`
                  : `
                    <form class="comment-form" id="commentForm">
                      ${avatarHtml(state.user.display_name, state.user.role, "sm")}
                      <div class="comment-form-inner">
                        <textarea class="textarea" id="commentInput" placeholder="Написать комментарий…" maxlength="1500" required></textarea>
                        <div class="comment-form-actions">
                          <button type="submit" class="btn btn-primary btn-sm">Отправить</button>
                        </div>
                      </div>
                    </form>
                  `
              ) : `
                <div class="comment-guest-box">
                  <span>Войдите, чтобы оставлять комментарии и ставить оценки.</span>
                  <button class="btn btn-secondary btn-sm" type="button" id="commentLoginBtn">Войти</button>
                </div>
              `}

              <div class="comment-list" id="commentList"></div>
            </section>
          </div>

          <aside class="related-panel">
            <h3>Далее</h3>
            <div class="related-list">
              ${related.map((item) => `
                <div class="related-card" data-watch-id="${item.id}">
                  <div class="related-thumb">
                    ${item.thumbnail_url ? `<img src="${escapeHtml(item.thumbnail_url)}" alt="${escapeHtml(item.title)}" loading="lazy" />` : `<div class="thumb-placeholder">${ICONS.video}</div>`}
                    <div class="thumb-badge-top">${thumbStatusBadge(item.status)}</div>
                    <span class="thumb-duration">${formatDuration(item.duration)}</span>
                  </div>
                  <div class="related-info">
                    <div class="related-title">${escapeHtml(item.title)}</div>
                    <div class="related-meta">${escapeHtml(item.author_display_name)}</div>
                    <div class="related-meta">${formatViews(item.views)}</div>
                  </div>
                </div>
              `).join("") || `<div class="muted">Других роликов пока нет.</div>`}
            </div>
          </aside>
        </div>
      `;

      $$("[data-watch-id]", main).forEach((el) => {
        el.addEventListener("click", () => {
          location.hash = `#/watch/${el.dataset.watchId}`;
        });
      });

      // заглушка 18+
      const confirmAgeBtn = $("#confirmAgeBtn");
      if (confirmAgeBtn) {
        confirmAgeBtn.addEventListener("click", () => {
          state.ageConfirmedFor.add(video.id);
          const ov = $("#ageOverlay");
          if (ov) ov.remove();
          const player = $("#videoPlayer");
          if (player) player.play().catch(() => {});
        });
      }

      // считаем просмотр один раз
      const player = $("#videoPlayer");
      if (player) {
        state.viewRegisteredFor = null;
        player.addEventListener("play", async () => {
          if (state.viewRegisteredFor === video.id) return;
          state.viewRegisteredFor = video.id;
          try {
            const res = await api(`/api/videos/${video.id}/view`, { method: "POST" });
            if (res && typeof res.views === "number") {
              $("#viewCountLabel").textContent = formatViews(res.views);
            }
          } catch {
            // ignore
          }
        });
      }

      // реакции
      const sendReaction = async (val) => {
        if (!state.user) {
          toast("Войдите в аккаунт, чтобы ставить оценки", "info");
          openAuthModal("login");
          return;
        }
        try {
          const res = await api(`/api/videos/${video.id}/reaction`, {
            method: "POST",
            json: { value: val },
          });
          $("#likeCount").textContent = String(res.likes);
          $("#dislikeCount").textContent = String(res.dislikes);
          $("#likeBtn").classList.toggle("active-like", res.user_reaction === 1);
          $("#dislikeBtn").classList.toggle("active-dislike", res.user_reaction === -1);
        } catch (err) {
          toast(err.message, "error");
        }
      };
      $("#likeBtn").addEventListener("click", () => sendReaction(1));
      $("#dislikeBtn").addEventListener("click", () => sendReaction(-1));

      const restrictBtn = $("#watchRestrictBtn");
      if (restrictBtn) {
        restrictBtn.addEventListener("click", () => {
          openRestrictionModal(video, () => renderWatchView(video.id));
        });
      }

      const deleteBtn = $("#watchDeleteBtn");
      if (deleteBtn) {
        deleteBtn.addEventListener("click", async () => {
          const ok = await askConfirm("Удалить видео?", `Ролик «${video.title}» будет удалён без возможности восстановления.`, "Удалить");
          if (!ok) return;
          try {
            await api(`/api/videos/${video.id}`, { method: "DELETE" });
            toast("Видео удалено", "success");
            location.hash = "#/";
          } catch (err) {
            toast(err.message, "error");
          }
        });
      }

      // комментарии
      let currentComments = comments.slice();
      const renderComments = () => {
        const list = $("#commentList");
        $("#commentsCountBadge").textContent = String(currentComments.length);
        if (!currentComments.length) {
          list.innerHTML = `<div class="muted" style="padding:12px 0;font-size:13px;">Пока нет комментариев.</div>`;
          return;
        }
        list.innerHTML = currentComments.map((c) => `
          <div class="comment-item" data-comment-id="${c.id}">
            ${avatarHtml(c.author_display_name, c.author_role, "sm")}
            <div class="comment-body">
              <div class="comment-top">
                <span class="comment-author">${escapeHtml(c.author_display_name)}</span>
                ${roleTag(c.author_role)}
                <span class="comment-time">${formatDateTime(c.created_at)}</span>
                ${c.can_delete ? `<button class="icon-btn btn-icon-only comment-del-btn" type="button" data-del-comment="${c.id}" title="Удалить комментарий" aria-label="Удалить комментарий">${ICONS.trash}</button>` : ""}
              </div>
              <p class="comment-text">${escapeHtml(c.text)}</p>
            </div>
          </div>
        `).join("");

        $$("[data-del-comment]", list).forEach((btn) => {
          btn.addEventListener("click", async () => {
            const cid = Number(btn.dataset.delComment);
            const ok = await askConfirm("Удалить комментарий?", "Комментарий будет удалён без возможности восстановления.", "Удалить");
            if (!ok) return;
            try {
              await api(`/api/comments/${cid}`, { method: "DELETE" });
              currentComments = currentComments.filter((x) => x.id !== cid);
              renderComments();
              toast("Комментарий удалён", "success");
            } catch (err) {
              toast(err.message, "error");
            }
          });
        });
      };
      renderComments();

      const commentLoginBtn = $("#commentLoginBtn");
      if (commentLoginBtn) commentLoginBtn.addEventListener("click", () => openAuthModal("login"));

      const commentForm = $("#commentForm");
      if (commentForm) {
        commentForm.addEventListener("submit", async (e) => {
          e.preventDefault();
          const input = $("#commentInput");
          const text = input.value.trim();
          if (!text) return;
          try {
            const created = await api(`/api/videos/${video.id}/comments`, {
              method: "POST",
              json: { text },
            });
            currentComments.unshift(created);
            input.value = "";
            renderComments();
            toast("Комментарий опубликован", "success");
          } catch (err) {
            toast(err.message, "error");
          }
        });
      }
    } catch (err) {
      main.innerHTML = `
        <div class="empty-state">
          <h3>Не удалось открыть видео</h3>
          <p>${escapeHtml(err.message)}</p>
          <a href="#/" class="btn btn-secondary">К каталогу</a>
        </div>
      `;
    }
  }

  function renderUploadView() {
    const main = $("#mainView");
    if (!state.user) {
      main.innerHTML = `
        <div class="empty-state">
          <h3>Требуется вход</h3>
          <p>Войдите в аккаунт, чтобы загружать видеоролики.</p>
          <button class="btn btn-primary" type="button" id="uploadGateLogin">Войти</button>
        </div>
      `;
      $("#uploadGateLogin").addEventListener("click", () => openAuthModal("login"));
      return;
    }

    const exts = state.meta.allowed_extensions.map((e) => e.replace(".", "").toUpperCase()).join(", ");

    main.innerHTML = `
      <div class="page-header">
        <div>
          <h1 class="page-title">Загрузка видео</h1>
          <p class="page-subtitle">${escapeHtml(exts)} · до ${state.meta.max_upload_mb} МБ</p>
        </div>
      </div>

      <div class="upload-layout">
        <form id="uploadForm">
          <div class="dropzone" id="dropzone">
            <input type="file" id="videoFileInput" accept=".mp4,.webm,.mov,video/mp4,video/webm,video/quicktime" class="hidden" />
            <div class="dropzone-icon">${ICONS.uploadLg}</div>
            <div class="dropzone-title" id="selectedFileTitle">Выберите файл или перетащите сюда</div>
            <div class="dropzone-sub" id="selectedFileLabel">Поддерживаются ${escapeHtml(exts)} до ${state.meta.max_upload_mb} МБ</div>
          </div>

          <div class="form-group" style="margin-top:20px;">
            <label class="form-label" for="uploadTitle">Название</label>
            <input class="input" type="text" id="uploadTitle" maxlength="160" placeholder="Название ролика" required />
          </div>

          <div class="form-group">
            <label class="form-label" for="uploadCategory">Категория</label>
            <select class="select select-full" id="uploadCategory">
              ${state.meta.categories.map((cat) => `<option value="${escapeHtml(cat)}">${escapeHtml(cat)}</option>`).join("")}
            </select>
          </div>

          <div class="form-group">
            <label class="form-label" for="uploadDescription">Описание</label>
            <textarea class="textarea" id="uploadDescription" maxlength="4000" placeholder="Необязательно"></textarea>
          </div>

          <div id="uploadError" class="form-error hidden"></div>

          <div id="uploadProgressWrap" class="progress-wrap hidden">
            <div class="progress-head">
              <span id="uploadProgressText">Загрузка…</span>
              <strong id="uploadProgressPct">0%</strong>
            </div>
            <div class="progress-track"><div class="progress-fill" id="uploadProgressFill"></div></div>
          </div>

          <div class="upload-actions">
            <a href="#/" class="btn btn-ghost">Отмена</a>
            <button type="submit" class="btn btn-accent" id="uploadSubmitBtn">Опубликовать</button>
          </div>
        </form>

        <div>
          <div class="preview-panel-label">Предпросмотр</div>
          <video class="preview-video hidden" id="localPreviewVideo" controls muted playsinline></video>
          <div class="preview-empty" id="localPreviewEmpty">
            ${ICONS.video}
            <span>Здесь появится выбранный ролик</span>
          </div>
          <div class="preview-meta-list hidden" id="localPreviewMeta">
            <div class="preview-meta-row"><span>Файл</span><strong id="metaFileName">—</strong></div>
            <div class="preview-meta-row"><span>Размер</span><strong id="metaFileSize">—</strong></div>
            <div class="preview-meta-row"><span>Формат</span><strong id="metaFileType">—</strong></div>
          </div>
        </div>
      </div>
    `;

    let selectedFile = null;
    let previewUrl = null;
    const dropzone = $("#dropzone");
    const fileInput = $("#videoFileInput");
    const titleInput = $("#uploadTitle");
    const errBox = $("#uploadError");

    const applyFile = (file) => {
      errBox.classList.add("hidden");
      if (!file) return;
      const ext = "." + (file.name.split(".").pop() || "").toLowerCase();
      if (!state.meta.allowed_extensions.includes(ext)) {
        errBox.textContent = `Формат ${ext} не поддерживается. Доступны: ${state.meta.allowed_extensions.join(", ")}.`;
        errBox.classList.remove("hidden");
        return;
      }
      if (file.size > state.meta.max_upload_mb * 1024 * 1024) {
        errBox.textContent = `Размер файла (${formatBytes(file.size)}) превышает лимит ${state.meta.max_upload_mb} МБ.`;
        errBox.classList.remove("hidden");
        return;
      }
      selectedFile = file;
      $("#selectedFileTitle").textContent = file.name;
      $("#selectedFileLabel").textContent = `${formatBytes(file.size)} · нажмите, чтобы заменить`;
      if (!titleInput.value.trim()) {
        titleInput.value = file.name.replace(/\.[^.]+$/, "").replace(/[_-]+/g, " ").trim().slice(0, 160);
      }
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      previewUrl = URL.createObjectURL(file);
      const pv = $("#localPreviewVideo");
      pv.src = previewUrl;
      pv.classList.remove("hidden");
      $("#localPreviewEmpty").classList.add("hidden");
      $("#localPreviewMeta").classList.remove("hidden");
      $("#metaFileName").textContent = file.name;
      $("#metaFileSize").textContent = formatBytes(file.size);
      $("#metaFileType").textContent = ext.replace(".", "").toUpperCase();
    };

    dropzone.addEventListener("click", () => fileInput.click());
    fileInput.addEventListener("change", () => applyFile(fileInput.files[0]));
    dropzone.addEventListener("dragover", (e) => {
      e.preventDefault();
      dropzone.classList.add("dragover");
    });
    dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));
    dropzone.addEventListener("drop", (e) => {
      e.preventDefault();
      dropzone.classList.remove("dragover");
      if (e.dataTransfer.files && e.dataTransfer.files[0]) applyFile(e.dataTransfer.files[0]);
    });

    $("#uploadForm").addEventListener("submit", (e) => {
      e.preventDefault();
      errBox.classList.add("hidden");
      if (!selectedFile) {
        errBox.textContent = "Выберите видеофайл.";
        errBox.classList.remove("hidden");
        return;
      }
      const title = titleInput.value.trim();
      if (!title) {
        errBox.textContent = "Укажите название ролика.";
        errBox.classList.remove("hidden");
        return;
      }
      const description = $("#uploadDescription").value.trim();
      const category = $("#uploadCategory").value;

      const submitBtn = $("#uploadSubmitBtn");
      submitBtn.disabled = true;
      const progWrap = $("#uploadProgressWrap");
      const progFill = $("#uploadProgressFill");
      const progPct = $("#uploadProgressPct");
      const progText = $("#uploadProgressText");
      progWrap.classList.remove("hidden");
      progFill.style.width = "0%";
      progPct.textContent = "0%";
      progText.textContent = "Отправка файла…";

      const xhr = new XMLHttpRequest();
      xhr.open("POST", "/api/videos/upload", true);
      xhr.withCredentials = true;
      if (state.token) xhr.setRequestHeader("Authorization", `Bearer ${state.token}`);
      xhr.setRequestHeader("Content-Type", selectedFile.type || "application/octet-stream");
      xhr.setRequestHeader("X-Filename", encodeURIComponent(selectedFile.name));
      xhr.setRequestHeader("X-Title", encodeURIComponent(title));
      xhr.setRequestHeader("X-Description", encodeURIComponent(description));
      xhr.setRequestHeader("X-Category", encodeURIComponent(category));

      xhr.upload.addEventListener("progress", (ev) => {
        if (!ev.lengthComputable) return;
        const pct = Math.min(100, Math.round((ev.loaded / ev.total) * 100));
        progFill.style.width = `${pct}%`;
        progPct.textContent = `${pct}%`;
        progText.textContent = pct < 100
          ? `${formatBytes(ev.loaded)} / ${formatBytes(ev.total)}`
          : "Обработка видео…";
      });

      xhr.addEventListener("load", () => {
        submitBtn.disabled = false;
        let payload = null;
        try { payload = JSON.parse(xhr.responseText); } catch { payload = null; }
        if (xhr.status >= 200 && xhr.status < 300 && payload) {
          toast("Видео загружено", "success");
          if (previewUrl) URL.revokeObjectURL(previewUrl);
          location.hash = `#/watch/${payload.id}`;
        } else {
          errBox.textContent = (payload && payload.detail) ? payload.detail : `Ошибка загрузки (${xhr.status})`;
          errBox.classList.remove("hidden");
          progWrap.classList.add("hidden");
        }
      });

      xhr.addEventListener("error", () => {
        submitBtn.disabled = false;
        errBox.textContent = "Сетевая ошибка при загрузке.";
        errBox.classList.remove("hidden");
        progWrap.classList.add("hidden");
      });

      xhr.send(selectedFile);
    });
  }

  async function renderMyVideosView() {
    const main = $("#mainView");
    if (!state.user) {
      main.innerHTML = `
        <div class="empty-state">
          <h3>Требуется вход</h3>
          <p>Войдите в аккаунт, чтобы управлять загруженными роликами.</p>
          <button class="btn btn-primary" type="button" id="myVideosLoginBtn">Войти</button>
        </div>
      `;
      $("#myVideosLoginBtn").addEventListener("click", () => openAuthModal("login"));
      return;
    }

    main.innerHTML = `<div class="loader-wrap"><div class="spinner"></div></div>`;
    try {
      const videos = await api("/api/my/videos");
      const stats = {
        total: videos.length,
        active: videos.filter((v) => v.status === "active").length,
        age: videos.filter((v) => v.status === "age_restricted").length,
        restricted: videos.filter((v) => v.status === "hidden" || v.status === "blocked").length,
      };

      main.innerHTML = `
        <div class="page-header">
          <div>
            <h1 class="page-title">Мои видео</h1>
            <p class="page-subtitle">Загруженные ролики и статусы модерации</p>
          </div>
        </div>

        ${videos.length ? `
          <div class="metrics-strip">
            <div class="metric-cell">
              <div class="metric-label">Всего</div>
              <div class="metric-value">${stats.total}</div>
            </div>
            <div class="metric-cell">
              <div class="metric-label"><span class="status-dot" style="background:var(--ok);"></span>Активно</div>
              <div class="metric-value">${stats.active}</div>
            </div>
            <div class="metric-cell">
              <div class="metric-label"><span class="status-dot" style="background:var(--warn);"></span>18+</div>
              <div class="metric-value">${stats.age}</div>
            </div>
            <div class="metric-cell">
              <div class="metric-label"><span class="status-dot" style="background:var(--danger);"></span>Скрыто / блок</div>
              <div class="metric-value">${stats.restricted}</div>
            </div>
          </div>

          <div class="my-video-list">
            ${videos.map((v) => `
              <div class="my-video-row">
                <div class="my-video-thumb" data-watch-id="${v.id}">
                  ${v.thumbnail_url ? `<img src="${escapeHtml(v.thumbnail_url)}" alt="${escapeHtml(v.title)}" />` : `<div class="thumb-placeholder">${ICONS.video}</div>`}
                  <span class="thumb-duration">${formatDuration(v.duration)}</span>
                </div>
                <div>
                  <h3 class="my-video-title"><a href="#/watch/${v.id}">${escapeHtml(v.title)}</a></h3>
                  <div class="my-video-meta">
                    ${statusTag(v.status)}
                    <span>·</span>
                    <span>${escapeHtml(v.category)}</span>
                    <span>·</span>
                    <span>${formatDate(v.created_at)}</span>
                    <span>·</span>
                    <span>${formatViews(v.views)}</span>
                    <span>·</span>
                    <span>${v.likes} ${pluralRu(v.likes, "лайк", "лайка", "лайков")}</span>
                    <span>·</span>
                    <span>${v.comments_count} ${pluralRu(v.comments_count, "комментарий", "комментария", "комментариев")}</span>
                  </div>
                  ${v.status !== "active" && v.restriction_reason ? `
                    <div class="restriction-callout status-${escapeHtml(v.status)}" style="margin-top:10px;">
                      <span>${escapeHtml(v.restriction_reason)}</span>
                    </div>
                  ` : ""}
                </div>
                <div class="my-video-actions">
                  <a href="#/watch/${v.id}" class="btn btn-secondary btn-sm">Открыть</a>
                  <button class="icon-btn btn-icon-only btn-danger" type="button" data-del-video="${v.id}" data-del-title="${escapeHtml(v.title)}" title="Удалить">${ICONS.trash}</button>
                </div>
              </div>
            `).join("")}
          </div>
        ` : `
          <div class="empty-state">
            <h3>У вас пока нет видео</h3>
            <p>Загрузите первый ролик — здесь будут отображаться просмотры и статус модерации.</p>
            <a href="#/upload" class="btn btn-primary">Загрузить видео</a>
          </div>
        `}
      `;

      $$("[data-watch-id]", main).forEach((el) => {
        el.addEventListener("click", () => { location.hash = `#/watch/${el.dataset.watchId}`; });
      });

      $$("[data-del-video]", main).forEach((btn) => {
        btn.addEventListener("click", async () => {
          const id = Number(btn.dataset.delVideo);
          const ok = await askConfirm("Удалить видео?", `Ролик «${btn.dataset.delTitle}» будет удалён без возможности восстановления.`, "Удалить");
          if (!ok) return;
          try {
            await api(`/api/videos/${id}`, { method: "DELETE" });
            toast("Видео удалено", "success");
            renderMyVideosView();
          } catch (err) {
            toast(err.message, "error");
          }
        });
      });
    } catch (err) {
      main.innerHTML = `<div class="empty-state"><h3>Ошибка</h3><p>${escapeHtml(err.message)}</p></div>`;
    }
  }

  async function renderAdminView() {
    const main = $("#mainView");
    if (!state.user || state.user.role !== "admin") {
      main.innerHTML = `
        <div class="empty-state">
          <h3>Доступ запрещён</h3>
          <p>Раздел доступен только администраторам платформы.</p>
          ${!state.user ? `<button class="btn btn-primary" type="button" id="adminLoginBtn">Войти</button>` : `<a href="#/" class="btn btn-secondary">К каталогу</a>`}
        </div>
      `;
      const btn = $("#adminLoginBtn");
      if (btn) btn.addEventListener("click", () => openAuthModal("login"));
      return;
    }

    main.innerHTML = `<div class="loader-wrap"><div class="spinner"></div></div>`;

    try {
      const stats = await api("/api/admin/stats");
      const a = state.adminState;

      main.innerHTML = `
        <div class="page-header">
          <div>
            <h1 class="page-title">Модерация</h1>
            <p class="page-subtitle">Управление статусами роликов и список пользователей</p>
          </div>
        </div>

        <div class="metrics-strip" id="adminKpiGrid">
          <div class="metric-cell">
            <div class="metric-label">Всего видео</div>
            <div class="metric-value">${stats.total_videos}</div>
            <div class="metric-sub">Активных: ${stats.active_videos}</div>
          </div>
          <div class="metric-cell">
            <div class="metric-label"><span class="status-dot" style="background:var(--warn);"></span>Ограничены</div>
            <div class="metric-value">${stats.age_restricted_videos + stats.hidden_videos}</div>
            <div class="metric-sub">18+: ${stats.age_restricted_videos} · скрыто: ${stats.hidden_videos}</div>
          </div>
          <div class="metric-cell">
            <div class="metric-label"><span class="status-dot" style="background:var(--danger);"></span>Заблокированы</div>
            <div class="metric-value">${stats.blocked_videos}</div>
            <div class="metric-sub">Недоступны к просмотру</div>
          </div>
          <div class="metric-cell">
            <div class="metric-label">Пользователи</div>
            <div class="metric-value">${stats.total_users}</div>
            <div class="metric-sub">Комментариев: ${stats.total_comments}</div>
          </div>
          <div class="metric-cell">
            <div class="metric-label">Просмотры</div>
            <div class="metric-value">${formatNumber(stats.total_views)}</div>
            <div class="metric-sub">Лайки: ${stats.total_likes} · дизл.: ${stats.total_dislikes}</div>
          </div>
        </div>

        <div class="underline-tabs">
          <button class="tab-btn ${a.tab === "videos" ? "active" : ""}" type="button" data-admin-tab="videos">Видеоролики</button>
          <button class="tab-btn ${a.tab === "users" ? "active" : ""}" type="button" data-admin-tab="users">Пользователи</button>
        </div>

        <div id="adminTabContent"></div>
      `;

      $$("[data-admin-tab]", main).forEach((btn) => {
        btn.addEventListener("click", () => {
          state.adminState.tab = btn.dataset.adminTab;
          renderAdminView();
        });
      });

      const tabWrap = $("#adminTabContent");
      if (a.tab === "videos") {
        tabWrap.innerHTML = `
          <div class="admin-toolbar">
            <div class="admin-search-wrap">
              ${ICONS.search}
              <input class="input" type="text" id="adminSearchInput" value="${escapeHtml(a.search)}" placeholder="Название, автор или причина" />
            </div>
            <select class="select" id="adminStatusFilter" aria-label="Фильтр по статусу">
              <option value="all" ${a.status === "all" ? "selected" : ""}>Все статусы</option>
              <option value="active" ${a.status === "active" ? "selected" : ""}>Активные</option>
              <option value="age_restricted" ${a.status === "age_restricted" ? "selected" : ""}>18+</option>
              <option value="hidden" ${a.status === "hidden" ? "selected" : ""}>Скрытые</option>
              <option value="blocked" ${a.status === "blocked" ? "selected" : ""}>Заблокированные</option>
            </select>
            <select class="select" id="adminSortFilter" aria-label="Сортировка">
              <option value="newest" ${a.sort === "newest" ? "selected" : ""}>Сначала новые</option>
              <option value="views" ${a.sort === "views" ? "selected" : ""}>По просмотрам</option>
              <option value="likes" ${a.sort === "likes" ? "selected" : ""}>По лайкам</option>
              <option value="title" ${a.sort === "title" ? "selected" : ""}>По названию</option>
            </select>
          </div>
          <div id="adminVideosTable"><div class="loader-wrap"><div class="spinner"></div></div></div>
        `;

        const loadAdminVideos = async () => {
          const tableWrap = $("#adminVideosTable");
          const params = new URLSearchParams();
          if (state.adminState.search.trim()) params.set("search", state.adminState.search.trim());
          params.set("status", state.adminState.status);
          params.set("sort", state.adminState.sort);
          try {
            const list = await api(`/api/admin/videos?${params.toString()}`);
            if (!list.length) {
              tableWrap.innerHTML = `<div class="empty-state"><h3>Ничего не найдено</h3><p>Попробуйте изменить фильтр или поисковый запрос.</p></div>`;
              return;
            }
            tableWrap.innerHTML = `
              <div class="table-wrap">
                <table class="data-table">
                  <thead>
                    <tr>
                      <th>Видео</th>
                      <th>Автор</th>
                      <th>Дата</th>
                      <th>Активность</th>
                      <th>Статус</th>
                      <th>Действия</th>
                    </tr>
                  </thead>
                  <tbody>
                    ${list.map((v) => `
                      <tr>
                        <td>
                          <div class="table-video-cell">
                            <div class="table-thumb">
                              ${v.thumbnail_url ? `<img src="${escapeHtml(v.thumbnail_url)}" alt="" />` : `<div class="thumb-placeholder">${ICONS.video}</div>`}
                            </div>
                            <div style="min-width:0;">
                              <div class="table-video-title">${escapeHtml(v.title)}</div>
                              <div class="table-video-sub">${escapeHtml(v.category)} · ${formatDuration(v.duration)}</div>
                            </div>
                          </div>
                        </td>
                        <td>
                          <div style="font-size:13px;font-weight:500;">${escapeHtml(v.author_display_name)}</div>
                          <div class="table-video-sub">@${escapeHtml(v.author_username)}</div>
                        </td>
                        <td class="muted tabular" style="font-size:12.5px;white-space:nowrap;">${formatDate(v.created_at)}</td>
                        <td>
                          <div class="table-metrics-main">${formatViews(v.views)}</div>
                          <div class="table-metrics-sub">${v.likes} / ${v.dislikes} · ${v.comments_count} комм.</div>
                        </td>
                        <td>
                          ${statusTag(v.status)}
                          ${v.restriction_reason ? `<div class="table-reason">${escapeHtml(v.restriction_reason)}</div>` : ""}
                        </td>
                        <td>
                          <div class="table-actions">
                            <a href="#/watch/${v.id}" class="btn btn-ghost btn-sm">Смотреть</a>
                            <button class="btn btn-secondary btn-sm" type="button" data-restrict-id="${v.id}">Статус</button>
                            <button class="icon-btn btn-icon-only btn-danger" type="button" data-admin-del="${v.id}" data-admin-del-title="${escapeHtml(v.title)}" title="Удалить">${ICONS.trash}</button>
                          </div>
                        </td>
                      </tr>
                    `).join("")}
                  </tbody>
                </table>
              </div>
            `;

            const byId = new Map(list.map((x) => [x.id, x]));
            $$("[data-restrict-id]", tableWrap).forEach((btn) => {
              btn.addEventListener("click", () => {
                const video = byId.get(Number(btn.dataset.restrictId));
                openRestrictionModal(video, () => renderAdminView());
              });
            });
            $$("[data-admin-del]", tableWrap).forEach((btn) => {
              btn.addEventListener("click", async () => {
                const id = Number(btn.dataset.adminDel);
                const ok = await askConfirm("Удалить видео?", `Ролик «${btn.dataset.adminDelTitle}» будет полностью удалён с сервера.`, "Удалить");
                if (!ok) return;
                try {
                  await api(`/api/videos/${id}`, { method: "DELETE" });
                  toast("Видео удалено", "success");
                  renderAdminView();
                } catch (err) {
                  toast(err.message, "error");
                }
              });
            });
          } catch (err) {
            tableWrap.innerHTML = `<div class="empty-state"><h3>Ошибка</h3><p>${escapeHtml(err.message)}</p></div>`;
          }
        };

        let searchTimer = null;
        $("#adminSearchInput").addEventListener("input", (e) => {
          state.adminState.search = e.target.value;
          clearTimeout(searchTimer);
          searchTimer = setTimeout(loadAdminVideos, 200);
        });
        $("#adminStatusFilter").addEventListener("change", (e) => {
          state.adminState.status = e.target.value;
          loadAdminVideos();
        });
        $("#adminSortFilter").addEventListener("change", (e) => {
          state.adminState.sort = e.target.value;
          loadAdminVideos();
        });

        await loadAdminVideos();
      } else {
        const users = await api("/api/admin/users");
        tabWrap.innerHTML = `
          <div class="table-wrap">
            <table class="data-table">
              <thead>
                <tr>
                  <th>Пользователь</th>
                  <th>Email</th>
                  <th>Роль</th>
                  <th>Видео</th>
                  <th>Комментарии</th>
                  <th>Регистрация</th>
                </tr>
              </thead>
              <tbody>
                ${users.map((u) => `
                  <tr>
                    <td>
                      <div style="display:flex;align-items:center;gap:10px;">
                        ${avatarHtml(u.display_name, u.role, "sm")}
                        <div>
                          <div style="font-size:13.5px;font-weight:500;">${escapeHtml(u.display_name)}</div>
                          <div class="table-video-sub">@${escapeHtml(u.username)}</div>
                        </div>
                      </div>
                    </td>
                    <td class="muted">${escapeHtml(u.email)}</td>
                    <td>${roleTag(u.role, true)}</td>
                    <td class="tabular">${u.videos_count}</td>
                    <td class="tabular">${u.comments_count}</td>
                    <td class="muted tabular" style="text-align:right;white-space:nowrap;">${formatDate(u.created_at)}</td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        `;
      }
    } catch (err) {
      main.innerHTML = `<div class="empty-state"><h3>Ошибка</h3><p>${escapeHtml(err.message)}</p></div>`;
    }
  }

  // роутинг
  function handleRoute() {
    renderChrome();
    const rawHash = location.hash || "#/";
    const watchMatch = rawHash.match(/^#\/watch\/(\d+)/);
    if (watchMatch) {
      renderWatchView(Number(watchMatch[1]));
    } else if (rawHash.startsWith("#/upload")) {
      renderUploadView();
    } else if (rawHash.startsWith("#/my-videos")) {
      renderMyVideosView();
    } else if (rawHash.startsWith("#/admin")) {
      renderAdminView();
    } else {
      renderHomeView();
    }
    window.scrollTo({ top: 0, behavior: "instant" });
  }

  // общие обработчики
  function bindEvents() {
    window.addEventListener("hashchange", handleRoute);

    // поиск
    const searchInput = $("#globalSearchInput");
    const searchClear = $("#globalSearchClear");
    $("#globalSearchForm").addEventListener("submit", (e) => {
      e.preventDefault();
      state.homeFilter.search = searchInput.value.trim();
      searchClear.classList.toggle("hidden", !searchInput.value.trim());
      if ((location.hash || "#/") !== "#/") {
        location.hash = "#/";
      } else {
        renderHomeView();
      }
    });
    searchInput.addEventListener("input", () => {
      searchClear.classList.toggle("hidden", !searchInput.value);
    });
    searchClear.addEventListener("click", () => {
      searchInput.value = "";
      searchClear.classList.add("hidden");
      state.homeFilter.search = "";
      if ((location.hash || "#/") === "#/") renderHomeView();
      searchInput.focus();
    });

    // горячие клавиши
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        ["authModal", "restrictionModal", "confirmModal"].forEach((id) => {
          if (!$(`#${id}`).classList.contains("hidden")) closeModal(id);
        });
        $("#mobileNavDrawer").classList.add("hidden");
        if (document.activeElement === searchInput) searchInput.blur();
        return;
      }
      if (
        e.key === "/" &&
        !e.ctrlKey && !e.metaKey && !e.altKey &&
        !["INPUT", "TEXTAREA", "SELECT"].includes((document.activeElement || {}).tagName)
      ) {
        e.preventDefault();
        searchInput.focus();
      }
    });

    // закрытие модалок
    document.addEventListener("click", (e) => {
      const closeBtn = e.target.closest("[data-close-modal]");
      if (closeBtn) closeModal(closeBtn.dataset.closeModal);
      if (e.target.classList.contains("modal-backdrop")) closeModal(e.target.id);
    });

    // вкладки входа
    $$(".auth-tab").forEach((btn) => {
      btn.addEventListener("click", () => openAuthModal(btn.dataset.authTab));
    });

    // подтверждение
    $("#confirmModalOk").addEventListener("click", () => {
      const r = state.confirmResolver;
      state.confirmResolver = null;
      $("#confirmModal").classList.add("hidden");
      if (r) r(true);
    });

    // мобильное меню
    $("#mobileMenuBtn").addEventListener("click", () => {
      $("#mobileNavDrawer").classList.toggle("hidden");
    });
  }

  // старт
  async function init() {
    bindEvents();
    try {
      const [meta, me] = await Promise.all([
        api("/api/meta").catch(() => null),
        api("/api/auth/me").catch(() => null),
      ]);
      if (meta) state.meta = meta;
      if (me) {
        state.user = me;
      } else {
        state.user = null;
        if (state.token) {
          state.token = null;
          localStorage.removeItem(TOKEN_KEY);
        }
      }
    } catch {
      // ignore
    }
    handleRoute();
  }

  init();
})();
