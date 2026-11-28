import { api } from "./api.js";
import { formatDateTime } from "./dateUtils.js";
import { iconLabel } from "./icons.js";

const escapeHtml = (value) =>
  String(value ?? "").replace(/[&<>"']/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[character]);

const formatDecimal = (value, decimals = 2) => {
  const num = Number(value);
  return Number.isFinite(num) ? num.toFixed(decimals) : "—";
};

const safeFetch = async (url) => {
  try {
    return await api(url);
  } catch {
    return null;
  }
};

function statusBadgeClass(estado) {
  const normalized = String(estado || "").toUpperCase();
  if (normalized === "DISPONIBLE" || normalized === "APROBADO") return "pill-teal";
  if (normalized === "PROGRAMADO") return "pill-cyan";
  if (normalized === "CERRADO" || normalized === "NO APROBADO") return "pill-muted";
  return "pill-amber";
}

function axisToneClass(percent) {
  if (percent >= 70) return "axis-high";
  if (percent >= 50) return "axis-mid";
  return "axis-low";
}

function renderOnboardingCard({ usersCount, questionsCount, quizzes, canUsers, canQuestions, canImports, canQuizzes }) {
  const publishedCount = quizzes.filter((q) => {
    const st = String(q.estado_efectivo || q.estado || "").toUpperCase();
    return st === "DISPONIBLE" || st === "PROGRAMADO" || st === "CERRADO";
  }).length;

  const steps = [
    {
      done: usersCount > 1,
      title: "Registrar estudiantes o docentes",
      hint: usersCount > 1 ? `${usersCount} cuentas registradas` : "Crea al menos una cuenta adicional",
      action: canUsers ? "users" : null,
      cta: "Ir a Usuarios",
    },
    {
      done: questionsCount > 0,
      title: "Cargar banco de preguntas",
      hint: questionsCount > 0 ? `${questionsCount} preguntas activas` : "Crea preguntas o importa un archivo Excel",
      action: canImports ? "imports" : (canQuestions ? "questions" : null),
      cta: canImports ? "Importar Excel" : "Ir al Banco",
    },
    {
      done: publishedCount > 0,
      title: "Publicar el primer simulacro",
      hint: publishedCount > 0 ? `${publishedCount} simulacro(s) publicado(s)` : "Configura un cuestionario y publícalo",
      action: canQuizzes ? "quizzes" : null,
      cta: "Ir a Cuestionarios",
    },
  ];

  const completed = steps.filter((s) => s.done).length;
  if (completed === steps.length) return "";
  const pct = Math.round((completed / steps.length) * 100);

  return `
    <section class="card home-onboarding">
      <div class="home-section-head">
        <h2>Puesta en marcha</h2>
        <span class="home-progress-pill">${completed} de ${steps.length}</span>
      </div>
      <div class="home-progress-track" role="progressbar" aria-valuenow="${pct}" aria-valuemin="0" aria-valuemax="100">
        <div class="home-progress-fill" style="width: ${pct}%"></div>
      </div>
      <div class="onboarding-steps">
        ${steps.map((step, idx) => `
          <div class="onboarding-step ${step.done ? "is-done" : ""}">
            <span class="step-index" aria-hidden="true">${step.done ? "✓" : idx + 1}</span>
            <div class="step-body">
              <strong>${escapeHtml(step.title)}</strong>
              <span>${escapeHtml(step.hint)}</span>
            </div>
            ${!step.done && step.action
              ? `<button class="action-icon-btn is-teal" type="button" data-home-nav="${step.action}">${iconLabel(step.action === "imports" ? "download" : "arrowRight", escapeHtml(step.cta))}</button>`
              : (step.done ? '<span class="step-done-tag">Listo</span>' : "")}
          </div>`).join("")}
      </div>
    </section>`;
}

function renderAxesSection(ejes, canReports) {
  const sorted = [...(ejes || [])].sort(
    (a, b) => Number(a.porcentaje_aciertos ?? 0) - Number(b.porcentaje_aciertos ?? 0)
  );
  return `
    <section class="card home-axes-card">
      <div class="home-section-head">
        <h2>Rendimiento por eje TyT</h2>
        ${canReports ? '<button class="link-button" type="button" data-home-nav="reports">Ver reportes</button>' : ""}
      </div>
      ${sorted.length ? `
        <div class="axes-list">
          ${sorted.map((axis) => {
            const pct = Math.max(0, Math.min(100, Number(axis.porcentaje_aciertos ?? 0)));
            const score = axis.nota != null ? `${formatDecimal(axis.nota, 2)} / 5.0` : "—";
            return `
              <div class="axis-row">
                <div class="axis-header">
                  <strong>${escapeHtml(axis.nombre)}</strong>
                  <span class="axis-metrics">
                    <strong>${pct.toFixed(1)}%</strong>
                    <span>· ${score} · ${Number(axis.preguntas_respondidas || 0)} resp.</span>
                  </span>
                </div>
                <div class="axis-bar-track">
                  <div class="axis-bar-fill ${axisToneClass(pct)}" style="width: ${pct}%"></div>
                </div>
              </div>`;
          }).join("")}
        </div>`
        : '<div class="home-empty">Sin datos por eje aún.</div>'}
    </section>`;
}

async function renderAdminHome({ container, profile, hasPermission, navigate }) {
  const canUsers = ["VER", "CREAR", "EDITAR", "DESACTIVAR"].some((a) => hasPermission("USUARIOS", a));
  const canQuestions = ["VER", "CREAR", "EDITAR", "DESACTIVAR"].some((a) => hasPermission("PREGUNTAS", a));
  const canQuizzes = ["GESTIONAR", "VER", "CREAR", "EDITAR", "DESACTIVAR"].some((a) => hasPermission("CUESTIONARIOS", a));
  const canImports = ["IMPORTAR", "CREAR", "VER"].some((a) => hasPermission("IMPORTACIONES", a)) || hasPermission("IMPORTACION", "IMPORTAR");
  const canReports = hasPermission("REPORTES", "VER");
  const canResults = hasPermission("RESULTADOS", "VER");

  const [usersData, questionsData, quizzesData, reportsGeneral, resultsData] = await Promise.all([
    canUsers ? safeFetch("/api/usuarios/?page_size=1") : Promise.resolve(null),
    canQuestions ? safeFetch("/api/preguntas/?page_size=1&estado=Activo") : Promise.resolve(null),
    canQuizzes ? safeFetch("/api/cuestionarios/") : Promise.resolve(null),
    canReports ? safeFetch("/reportes/api/?tipo=general") : Promise.resolve(null),
    (!canReports && canResults) ? safeFetch("/api/resultados/") : Promise.resolve(null),
  ]);

  const usersCount = typeof usersData?.count === "number"
    ? usersData.count
    : (Array.isArray(usersData) ? usersData.length : 0);
  const questionsCount = typeof questionsData?.count === "number"
    ? questionsData.count
    : (Array.isArray(questionsData) ? questionsData.length : 0);
  const quizzes = Array.isArray(quizzesData?.results)
    ? quizzesData.results
    : (Array.isArray(quizzesData) ? quizzesData : []);

  const activeQuizzes = quizzes.filter((q) => {
    const st = String(q.estado_efectivo || q.estado || "").toUpperCase();
    return st === "DISPONIBLE" || st === "PROGRAMADO";
  });
  const draftQuizzes = quizzes.filter(
    (q) => String(q.estado_efectivo || q.estado || "").toUpperCase() === "BORRADOR"
  );

  const indicadores = reportsGeneral?.indicadores || null;
  const totalIntentos = Number(indicadores?.intentos_finalizados ?? 0);
  const promedioText = totalIntentos > 0 ? `${formatDecimal(indicadores.promedio, 2)} / 5.0` : "—";
  const aprobacionText = totalIntentos > 0
    ? `${Number(indicadores.porcentaje_aprobacion || 0).toFixed(0)}% aprobación · ${totalIntentos} intentos`
    : "Sin intentos finalizados";

  const recentResults = Array.isArray(reportsGeneral?.resultados)
    ? reportsGeneral.resultados.slice(0, 5)
    : (Array.isArray(resultsData) ? resultsData.slice(0, 5) : []);

  const ejes = Array.isArray(reportsGeneral?.resumen?.top_ejes)
    ? reportsGeneral.resumen.top_ejes
    : [];

  const quickActions = [
    hasPermission("USUARIOS", "CREAR") && { id: "users", label: "Nuevo usuario", primary: true },
    canImports && { id: "imports", label: "Importar Excel", primary: false },
    (hasPermission("CUESTIONARIOS", "CREAR") || hasPermission("CUESTIONARIOS", "GESTIONAR")) && { id: "quizzes", label: "Nuevo cuestionario", primary: false },
    canReports && { id: "reports", label: "Ver reportes", primary: false },
  ].filter(Boolean);

  const onboardingHtml = renderOnboardingCard({
    usersCount,
    questionsCount,
    quizzes,
    canUsers,
    canQuestions,
    canImports,
    canQuizzes,
  });

  const recentQuizzesHtml = quizzes.length
    ? `<ul class="home-list">${quizzes.slice(0, 5).map((quiz) => {
        const estado = String(quiz.estado_efectivo || quiz.estado || "BORRADOR").toUpperCase();
        const qCount = Array.isArray(quiz.preguntas) ? quiz.preguntas.length : null;
        return `
          <li class="home-list-item">
            <div class="home-list-main">
              <strong>${escapeHtml(quiz.nombre)}</strong>
              <span>${qCount !== null ? `${qCount} preguntas · ` : ""}Cierra: ${escapeHtml(formatDateTime(quiz.fecha_cierre))}</span>
            </div>
            <span class="home-pill ${statusBadgeClass(estado)}">${escapeHtml(estado)}</span>
          </li>`;
      }).join("")}</ul>`
    : `<div class="home-empty">No hay cuestionarios registrados aún.${canQuizzes ? ' <button class="link-button" type="button" data-home-nav="quizzes">Crear el primero</button>' : ""}</div>`;

  const recentActivityHtml = recentResults.length
    ? `<ul class="home-list">${recentResults.map((row) => {
        const studentName = row.usuario || row.usuario_nombre || "Estudiante";
        const quizName = row.simulacro || row.cuestionario_nombre || "Simulacro";
        const score = row.nota != null
          ? `${formatDecimal(row.nota, 2)} / 5.0`
          : (row.calificacion_final != null ? formatDecimal(row.calificacion_final, 2) : "—");
        const passed = typeof row.aprobado === "boolean"
          ? row.aprobado
          : String(row.estado_aprobacion || "").toLowerCase() === "aprobado";
        return `
          <li class="home-list-item">
            <div class="home-list-main">
              <strong>${escapeHtml(studentName)}</strong>
              <span>${escapeHtml(quizName)}</span>
            </div>
            <div class="home-list-right">
              <strong>${escapeHtml(score)}</strong>
              <span class="home-pill ${passed ? "pill-teal" : "pill-muted"}">${passed ? "Aprobado" : "No aprobado"}</span>
            </div>
          </li>`;
      }).join("")}</ul>`
    : '<div class="home-empty">Aún no se han finalizado intentos de evaluación.</div>';

  container.innerHTML = `
    <div class="home-dashboard">
      ${onboardingHtml}
      <section class="home-kpi-grid" aria-label="Indicadores principales">
        <article class="card home-kpi-card">
          <span class="home-kpi-label">Usuarios</span>
          <strong class="home-kpi-value">${canUsers ? usersCount : "—"}</strong>
        </article>
        <article class="card home-kpi-card">
          <span class="home-kpi-label">Preguntas activas</span>
          <strong class="home-kpi-value">${canQuestions ? questionsCount : "—"}</strong>
        </article>
        <article class="card home-kpi-card">
          <span class="home-kpi-label">Cuestionarios activos</span>
          <strong class="home-kpi-value">${canQuizzes ? activeQuizzes.length : "—"}</strong>
        </article>
        <article class="card home-kpi-card">
          <span class="home-kpi-label">Promedio / 5,0</span>
          <strong class="home-kpi-value">${canReports ? promedioText : "—"}</strong>
          ${canReports && totalIntentos > 0 ? `<span class="home-kpi-sub">${escapeHtml(aprobacionText)}</span>` : ""}
        </article>
      </section>

      <div class="home-main-grid">
        <section class="card home-panel-card">
          <div class="home-section-head">
            <h2>Cuestionarios recientes</h2>
            ${canQuizzes ? '<button class="link-button" type="button" data-home-nav="quizzes">Ver todos</button>' : ""}
          </div>
          ${recentQuizzesHtml}
        </section>

        <section class="card home-panel-card">
          <div class="home-section-head">
            <h2>Actividad reciente</h2>
            ${canResults ? '<button class="link-button" type="button" data-home-nav="results">Ver todos</button>' : ""}
          </div>
          ${recentActivityHtml}
        </section>
      </div>

      ${canReports ? renderAxesSection(ejes, canReports) : ""}
    </div>`;

  container.querySelectorAll("[data-home-nav]").forEach((button) => {
    button.addEventListener("click", () => navigate(button.dataset.homeNav));
  });
}

async function renderStudentHome({ container, profile, hasPermission, navigate }) {
  const canAvailable = hasPermission("CUESTIONARIOS", "VER_DISPONIBLES");
  const canResults = hasPermission("RESULTADOS", "VER_PROPIA_NOTA") || hasPermission("RESULTADOS", "VER");

  const [availableData, myResultsData] = await Promise.all([
    canAvailable ? safeFetch("/api/cuestionarios/disponibles/") : Promise.resolve([]),
    canResults ? safeFetch("/api/intentos/mis-resultados/") : Promise.resolve([]),
  ]);

  const available = Array.isArray(availableData) ? availableData : (availableData?.results || []);
  const myResults = Array.isArray(myResultsData) ? myResultsData : (myResultsData?.results || []);
  const finished = myResults.filter((r) => r.calificacion_final != null);
  const avg = finished.length
    ? finished.reduce((acc, r) => acc + Number(r.calificacion_final || 0), 0) / finished.length
    : null;

  container.innerHTML = `
    <div class="home-dashboard">
      <section class="home-kpi-grid home-kpi-grid-3" aria-label="Resumen académico">
        <article class="card home-kpi-card">
          <span class="home-kpi-label">Pruebas disponibles</span>
          <strong class="home-kpi-value">${available.length}</strong>
        </article>
        <article class="card home-kpi-card">
          <span class="home-kpi-label">Intentos finalizados</span>
          <strong class="home-kpi-value">${finished.length}</strong>
        </article>
        <article class="card home-kpi-card">
          <span class="home-kpi-label">Promedio</span>
          <strong class="home-kpi-value">${avg !== null ? formatDecimal(avg, 2) : "—"}</strong>
        </article>
      </section>

      <div class="home-main-grid">
        <section class="card home-panel-card">
          <div class="home-section-head">
            <h2>Simulacros disponibles</h2>
            ${canAvailable ? '<button class="link-button" type="button" data-home-nav="available">Ver todos</button>' : ""}
          </div>
          ${available.length ? `<ul class="home-list">${available.slice(0, 5).map((quiz) => `
            <li class="home-list-item">
              <div class="home-list-main">
                <strong>${escapeHtml(quiz.nombre)}</strong>
                <span>${quiz.tiempo_limite_minutos} min · ${quiz.intentos_restantes} intento(s) · Cierra: ${escapeHtml(formatDateTime(quiz.fecha_cierre))}</span>
              </div>
              <button class="action-icon-btn is-primary" type="button" data-home-nav="available">${iconLabel("play", "Presentar")}</button>
            </li>`).join("")}</ul>`
            : '<div class="home-empty">Sin pruebas abiertas.</div>'}
        </section>

        <section class="card home-panel-card">
          <div class="home-section-head">
            <h2>Últimos resultados</h2>
            ${canResults ? '<button class="link-button" type="button" data-home-nav="results">Ver todos</button>' : ""}
          </div>
          ${finished.length ? `<ul class="home-list">${finished.slice(0, 5).map((item) => `
            <li class="home-list-item">
              <div class="home-list-main">
                <strong>${escapeHtml(item.cuestionario_nombre || "Simulacro")}</strong>
                <span>Intento #${item.numero_intento} · ${escapeHtml(formatDateTime(item.fecha_fin || item.fecha_inicio))}</span>
              </div>
              <div class="home-list-right">
                <strong>${formatDecimal(item.calificacion_final, 2)}</strong>
                <span class="home-pill ${item.aprobado ? "pill-teal" : "pill-muted"}">${item.aprobado ? "Aprobado" : "No aprobado"}</span>
              </div>
            </li>`).join("")}</ul>`
            : '<div class="home-empty">Sin resultados registrados.</div>'}
        </section>
      </div>
    </div>`;

  container.querySelectorAll("[data-home-nav]").forEach((button) => {
    button.addEventListener("click", () => navigate(button.dataset.homeNav));
  });
}

export async function renderHomeDashboard({ container, profile, hasPermission, navigate }) {
  container.innerHTML = '<div class="card home-loading">Cargando resumen de la plataforma…</div>';
  const isStudent = String(profile?.rol || "").toLowerCase() === "estudiante";
  if (isStudent) {
    await renderStudentHome({ container, profile, hasPermission, navigate });
  } else {
    await renderAdminHome({ container, profile, hasPermission, navigate });
  }
}
