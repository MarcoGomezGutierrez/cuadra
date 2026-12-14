import { Link } from 'react-router-dom'

const plural = (n: number, one: string, many: string) => `${n.toLocaleString('es-ES')} ${n === 1 ? one : many}`

const es = {
  languageName: 'Español',
  locale: 'es-ES',
  common: {
    save: 'Guardar', saved: 'Guardado.', cancel: 'Cancelar', close: 'Cerrar', add: 'Añadir', remove: 'Quitar', edit: 'Editar', delete: 'Borrar',
    loading: 'Cargando…', from: 'Desde', to: 'Hasta', project: 'Proyecto', total: 'Total', previous: 'Anterior', next: 'Siguiente',
    assigned: 'Asignado', logged: 'Imputado', status: 'Estado', realVsAssigned: 'Real vs. asignado', language: 'Idioma',
    internal: 'Interno / sin asignación', outside: 'Interno / fuera de asignación', finished: '(finalizado)',
  },
  status: { ok: 'En margen', over: 'Excedido', under: 'Muy por debajo', none: 'Sin asignación' },
  bar: (logged: string, target: string) => `${logged} de ${target}`,
  nav: {
    daily: 'Día a día', management: 'Gestión', settings: 'Ajustes', planning: 'Planificación', reports: 'Informes', projects: 'Proyectos',
    allocations: 'Asignaciones', history: 'Histórico', config: 'Configuración', tutorial: 'Tutorial', logout: 'Cerrar sesión',
  },
  login: {
    enter: 'Introduce tu contraseña', first: 'Primera vez: crea tu contraseña (mínimo 8 caracteres)', password: 'Contraseña',
    repeat: 'Repite la contraseña', mismatch: 'Las contraseñas no coinciden', submit: 'Entrar', create: 'Crear y entrar',
  },
  sync: {
    title: 'Leyendo Jira',
    phases: { idle: '', connect: 'Conectando', search: 'Buscando incidencias con horas tuyas', worklogs: 'Leyendo horas', classify: 'Asignando a proyectos', save: 'Guardando' },
    progress: (done: number, total: number) => `${done} de ${total} incidencias`,
    found: (issues: number, worklogs: number) => `${issues} incidencias · ${worklogs} registros de horas hasta ahora`,
    elapsed: (time: string) => `Llevas ${time}`,
    remaining: (time: string) => `Quedan unos ${time}`,
    estimating: 'Calculando el tiempo restante…',
    closingIn: (s: number) => `Se cierra en ${s} s`, paused: 'Detenido mientras tienes el ratón encima',
    cancel: 'Cancelar', cancelling: 'Cancelando…',
    cancelled: 'Lectura cancelada. Las horas guardadas siguen como estaban.',
  },
  planning: {
    title: 'Planificación',
    week: (from: string, to: string) => `Semana del ${from} al ${to}`,
    previousWeek: 'Semana anterior', nextWeek: 'Semana siguiente', today: 'Hoy',
    reading: 'Leyendo Jira…', reload: '⟳ Recargar desde Jira',
    start: <>Para empezar, <Link to="/configuracion">conecta Jira</Link> y <Link to="/proyectos">crea tus proyectos</Link>. El <Link to="/tutorial">tutorial</Link> lo explica paso a paso.</>,
    lastSync: (at: string) => `Última lectura de Jira: ${at}`, neverSynced: 'Todavía no se han leído horas de Jira.',
    loggedHours: 'Horas imputadas', ofWorkday: (h: string) => `de ${h} de jornada`,
    recommendedProjects: 'Recomendadas a proyectos', thisWeek: 'para esta semana',
    toLog: 'Por imputar', untilWeekEnd: 'hasta completar la semana',
    late: 'Atrasado sin imputar', pastDays: 'días ya pasados',
    outsideProjects: 'fuera de tus proyectos activos',
    balance: 'Balance acumulado', missing: 'te faltan en proyectos', extra: 'imputadas de más',
    todayTitle: (day: string, logged: string) => `Hoy · jornada ${day} · imputado ${logged}`,
    noToday: 'No hay horas recomendadas para hoy.',
    todayDetail: (logged: string, left: string) => `hoy llevas ${logged} · quedan ${left}`,
    byProject: 'Semana por proyecto', allocation: 'Asignación', recommended: 'Recomendado', pending: 'Pendiente',
    noHours: 'Sin horas esta semana.', noProjects: 'No hay proyectos con asignación esta semana.', days: 'Días', nothing: 'Nada esta semana.',
  },
  workday: {
    title: 'Balance de jornada',
    owed: (h: string) => `Llevas ${h} de menos.`,
    surplus: (h: string) => `Llevas ${h} de más.`,
    even: 'Vas al día con tu jornada.',
    more: (h: string, days: number, nextWeek: boolean) =>
      `Para dejarlo a cero ${nextWeek ? 'la semana que viene' : 'esta semana'}: ${h} más al día ${days === 1 ? 'en el día laborable que queda' : `durante ${days} días laborables`}.`,
    less: (h: string, days: number, nextWeek: boolean) =>
      `Para dejarlo a cero ${nextWeek ? 'la semana que viene' : 'esta semana'}: ${h} menos al día ${days === 1 ? 'en el día laborable que queda' : `durante ${days} días laborables`}.`,
    tooMuch: (h: string, nextWeek: boolean) =>
      `Es demasiado para compensarlo ${nextWeek ? 'la semana que viene' : 'esta semana'} (serían ${h} al día). Revisa en el desglose si faltan festivos, vacaciones o jornadas de 7h.`,
    period: (from: string, to: string, logged: string, capacity: string) =>
      `Del ${from} al ${to}: ${logged} imputadas de ${capacity} de jornada. Hoy no cuenta.`,
    byMonth: 'Desglose por meses', month: 'Mes', working: 'Jornada', difference: 'Diferencia', running: 'Acumulado',
    adjustment: 'Ajuste', adjust: 'Ajustar', adjustMonth: (month: string) => `Ajustar ${month}`,
    amount: 'Horas', reason: 'Motivo (opcional)', reasonExample: 'Mal imputado en Jira, completo en Sesame',
    save: 'Guardar', remove: 'Quitar ajuste', cancel: 'Cancelar', invalid: 'Horas no válidas. Ejemplos: 4h 10m, 4:10, -45m',
    help: 'En positivo compensa horas que trabajaste y no están en Jira; con «-» resta horas imputadas de más. Jira no se modifica.',
    includes: (h: string) => `Incluye ${h} de ajustes manuales.`,
  },
  kpiDetail: {
    day: 'Día', workday: 'Jornada', difference: 'Diferencia', noWork: 'No laborable', notYet: 'aún no ha pasado',
    loggedHelp: 'Todas tus horas de Jira de la semana (proyectos e internas) frente a tu jornada de cada día.',
    lateHelp: 'Compara, día a día, lo que debías imputar con lo que imputaste en los días ya pasados (hoy no cuenta). Las horas de más de un día compensan las que faltan en otro.',
    lateResult: (h: string) => `Atrasado sin imputar: ${h}.`,
    lateNone: 'No vas atrasado: has imputado al menos tu jornada de los días pasados.',
    toLogHelp: 'Lo que queda de jornada de la semana una vez descontado lo ya imputado.',
    toLogResult: (h: string) => `Por imputar: ${h}.`,
    recommendedHelp: 'Horas que te recomiendo dedicar a cada proyecto esta semana, según su asignación y lo que llevas acumulado.',
    balanceHelp: 'Cuánto te falta o te sobra en cada proyecto respecto a su asignación acumulada hasta ahora.',
    shouldHave: 'Debería llevar', balanceCol: 'Diferencia', owed: 'por imputar', excess: 'de más',
    internalHelp: 'Horas de Jira que no pertenecen a ninguno de tus proyectos activos.',
  },
  advice: {
    balanced: 'Al día.',
    behind: (gap: string) => `Faltan ${gap} acumuladas.`,
    ahead: (gap: string) => `Sobran ${gap} acumuladas.`,
    thisWeek: 'Se iguala esta semana con las horas recomendadas.',
    beforeEnd: (hours: string, behind: boolean, weeks: number) => `Para llegar igualado al final: unas ${hours} ${behind ? 'de más' : 'de menos'} por semana (quedan ${weeks} semanas).`,
    open: (weeks: number | null) => `Sin fecha de fin: se compensa semana a semana${weeks ? ` (unas ${weeks} semanas al ritmo máximo)` : ''}.`,
    unrecoverable: (hours: string, behind: boolean) => `No se llega a igualar: con el ajuste máximo quedarían ${hours} ${behind ? 'sin cubrir' : 'de exceso'}.`,
  },
  projects: {
    title: 'Proyectos', subtitle: 'Proyectos activos y de dónde salen sus horas', new: '+ Nuevo proyecto',
    editTitle: 'Editar proyecto', newTitle: 'Nuevo proyecto', name: 'Nombre', color: 'Color',
    sourcesTitle: 'De dónde se leen las horas', sourcesHelp: 'Indica dónde imputas de verdad. Puedes combinar varios.', howToLink: 'Cómo vincular',
    sourceType: 'Tipo de origen', sourceValue: 'Valor del origen', removeSource: 'Quitar origen', addSource: '+ Añadir origen',
    phasesTitle: 'Fases de asignación', phasesHelp: 'Cada fase tiene su porcentaje. Cambiarlo con una fase nueva no altera lo anterior. El fin es opcional.',
    removePhase: 'Quitar fase', changeFromToday: '+ Cambiar asignación desde hoy', saving: 'Guardando y leyendo Jira…',
    savedNoJira: (error: string) => `Guardado, pero no se pudo leer Jira: ${error}`,
    confirmFinish: (name: string) => `¿Dar por finalizado "${name}"? Pasará al histórico.`,
    confirmDelete: (name: string) => `¿Borrar "${name}" definitivamente? Se pierden sus fases y su histórico.`,
    since: (date: string) => `desde ${date}`, until: (date: string) => ` hasta ${date}`, noPhase: 'sin fase activa hoy',
    noSource: 'Sin origen de horas', finish: 'Finalizar', none: 'Aún no hay proyectos activos.',
  },
  kinds: {
    board: ['Board', 'URL del board o su número (ej. 6042)'],
    project: ['Proyecto Jira completo', 'Clave (ej. L4FADS) o URL'],
    issue: ['Incidencia concreta', 'Clave (ej. AHS2-1) o URL'],
    epic: ['Épica', 'Clave de la épica o URL'],
    jql: ['Consulta JQL', 'Ej. project = L4FADS AND labels = legado'],
  },
  allocations: {
    title: 'Asignaciones', subtitle: 'Porcentaje por proyecto a lo largo del año. Se editan desde cada proyecto.',
    over: 'Hay meses con más del 100% asignado. Revisa las fechas de las fases.', rest: 'Lo que no llega al 100% se considera tiempo interno.',
  },
  history: {
    title: 'Histórico', subtitle: 'Proyectos finalizados', none: 'No hay proyectos finalizados.', view: 'Ver histórico', reactivate: 'Reactivar',
    totalLogged: (hours: string) => `${hours} imputadas`, phase: 'Fase', open: 'abierta', byMonth: 'Por mes', month: 'Mes',
  },
  reports: {
    title: 'Informes', week: 'Semana', month: 'Mes', quarter: 'Trimestre', quarterShort: 'T',
    custom: 'Rango', from: 'Desde', to: 'Hasta', pickDates: 'Elige las dos fechas.',
    endBeforeStart: 'La fecha final no puede ser anterior a la inicial.',
    tooLong: (days: number) => `El rango no puede superar los ${days} días.`,
    capacity: 'Jornada del periodo', ofWorkday: (pct: number) => `${pct}% de la jornada`,
    byProject: 'Por proyecto', assignedToDate: 'Asignado hasta ayer', margin: 'Margen', noData: 'Sin datos en este periodo.',
    byWeek: 'Imputado por semana',
    weekTooltip: (logged: string, capacity: string, assigned: string) => `Imputado ${logged} · jornada ${capacity} · asignado ${assigned}`,
    legend: 'Barra de color: imputado. Fondo: jornada.', nothing: 'Nada en este periodo.',
  },
  config: {
    title: 'Configuración',
    tabs: { jira: 'Jira', workday: 'Jornada', days: 'Festivos y vacaciones', planning: 'Planificación', preferences: 'Preferencias', security: 'Seguridad' },
    jira: {
      title: 'Conexión con Jira', help: 'Solo lectura. El token se guarda cifrado y no vuelve a mostrarse.',
      url: 'URL de Jira', email: 'Email de Atlassian', token: 'API token', keep: 'Guardado · déjalo vacío para conservarlo',
      create: 'Crear un API token', createHelp: '(usa «Create API token», sin scopes). Caducan como máximo al año.',
      testing: 'Probando…', test: 'Probar y guardar', connected: (name: string) => `Conectado como ${name}.`,
    },
    workday: {
      title: (total: string) => `Jornada normal · ${total} semanales`,
      weekdays: ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes'], format: 'Usa el formato 8:45, 8h 45m o 7', save: 'Guardar jornada',
      specialTitle: 'Jornadas especiales (verano, Navidad)', specialHelp: 'Entre esas fechas, todos los días de lunes a viernes usan estas horas.',
      perDay: (hours: string) => `${hours} al día`, name: 'Nombre', namePlaceholder: 'Verano 2026', hoursPerDay: 'Horas/día', invalid: 'Horas no válidas',
    },
    days: {
      importTitle: 'Importar desde Sesame a través de tu calendario',
      importHelp: 'Es opcional y depende de que tu empresa permita publicar calendarios. Si no, márcalos a mano en el calendario. Así viajan los datos: Sesame → tu calendario de Outlook → enlace ICS → Cuadra.',
      guide: (
        <details className="guide">
          <summary>Cómo hacerlo paso a paso (solo si tu Outlook permite publicar)</summary>
          <p><strong>Compruébalo antes:</strong> en Outlook en la web, pulsa <strong>···</strong> (arriba a la derecha) → <strong>Configuración</strong> y escribe «publicar» en el buscador. Si no sale ningún resultado y en <strong>Calendario</strong> no aparece «Calendarios compartidos», tu cuenta no ofrece esta opción: márcalos a mano en el calendario. El botón <strong>Compartir</strong> del calendario no sirve, porque no genera un enlace ICS.</p>
          <h3>1. Vincula Sesame con Outlook (una sola vez)</h3>
          <ol>
            <li>Entra en Sesame desde el navegador con tu vista de empleado.</li>
            <li>Abre el apartado <strong>Vacaciones</strong> o <strong>Ausencias</strong>.</li>
            <li>Arriba a la izquierda, elige <strong>Outlook Calendar</strong>.</li>
            <li>Inicia sesión con tu cuenta de la empresa y pulsa <strong>Aceptar</strong> en los permisos.</li>
            <li>Abre tu calendario de Outlook y comprueba que aparecen tus vacaciones. Apunta cómo se titulan.</li>
          </ol>
          <h3>2. Publica el calendario en Outlook</h3>
          <ol>
            <li>Abre <a href="https://outlook.office.com/calendar" target="_blank" rel="noreferrer">Outlook en la web</a>.</li>
            <li>Pulsa <strong>···</strong> → <strong>Configuración</strong> → <strong>Calendario</strong> → <strong>Calendarios compartidos</strong>.</li>
            <li>En <strong>Publicar un calendario</strong>, elige el calendario donde has visto las vacaciones.</li>
            <li>En los permisos, elige ver <strong>títulos y ubicaciones</strong>. Con «solo disponibilidad» no se importa nada, porque faltan los títulos.</li>
            <li>Pulsa <strong>Publicar</strong> y copia el enlace <strong>ICS</strong> (no el HTML).</li>
          </ol>
          <h3>3. Impórtalo aquí</h3>
          <ol>
            <li>Pega el enlace en <strong>Enlace ICS</strong>.</li>
            <li>Comprueba que alguna palabra clave aparece en el título de tus vacaciones. Si no, añádela.</li>
            <li>Pulsa <strong>Importar</strong> y revisa el calendario de arriba.</li>
          </ol>
          <p><strong>Privacidad:</strong> cualquiera que tenga ese enlace puede ver los títulos de todas tus citas, no solo las vacaciones. No lo compartas y, si no quieres dejarlo activo, anula la publicación en la misma pantalla de Outlook después de importar.</p>
          <p><strong>Si no importa nada o falla:</strong></p>
          <ul>
            <li>Sesame no te deja vincular Outlook: puede que tu empresa lo tenga bloqueado.</li>
            <li>Importa 0 días: revisa las palabras clave y el nivel de permisos. Solo cuentan los eventos de día completo.</li>
            <li>Faltan festivos: márcalos a mano en el calendario.</li>
          </ul>
        </details>
      ),
      replaces: 'Cada importación sustituye a la anterior. Lo que hayas añadido a mano se respeta.',
      link: 'Enlace ICS', keepLink: 'Guardado · déjalo vacío para volver a leerlo', file: 'O fichero .ics',
      keywords: 'Palabras clave (separadas por comas)', import: 'Importar', imported: (n: number) => `Importados ${plural(n, 'día laborable', 'días laborables')}.`,
    },
    planning: {
      title: 'Cómo se calculan las recomendaciones',
      shift: 'Ajuste máximo por proyecto (%)', shiftHelp: 'Cuánto puede subir o bajar un proyecto en una semana, como % de las horas asignadas de la semana.',
      overtime: 'Horas extra máximas (minutos por semana)', overtimeHelp: '0 = solo se redistribuye entre tus proyectos, sin superar lo asignado.',
      under: 'Aviso «muy por debajo» (%)', underHelp: 'Se avisa si llevas este porcentaje menos de lo que tocaba hasta ayer.',
    },
    preferences: { unsavedTitle: 'Cambios sin guardar', unsavedText: 'Has cambiado las preferencias y no las has guardado. Si sales, se descartarán y se volverá a los valores guardados.', discard: 'Descartar cambios', stay: 'Seguir editando', title: 'Apariencia', theme: 'Tema', light: 'Claro', dark: 'Oscuro', accent: 'Color principal', sidebar: 'Color del menú lateral' },
    security: { title: 'Cambiar contraseña', current: 'Actual', new: 'Nueva', change: 'Cambiar', changed: 'Contraseña cambiada.' },
  },
  calendar: {
    title: (year: number) => `Calendario ${year}`, previousYear: 'Año anterior', thisYear: 'Este año', nextYear: 'Año siguiente',
    help: 'Pulsa el primer día y después el último para dar de alta vacaciones, festivos o ausencias. Para un solo día, púlsalo dos veces. Los fines de semana no se cuentan.',
    kinds: { vacation: 'Vacaciones', holiday: 'Festivo', absence: 'Ausencia' },
    months: ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'],
    weekdays: ['L', 'M', 'X', 'J', 'V', 'S', 'D'],
    days: (n: number) => plural(n, 'día', 'días'),
    workingDays: (n: number) => plural(n, 'día laborable', 'días laborables'),
    halfDay: 'Medio día', fullDay: 'Día completo', half: '(medio día)', pickLast: 'Pulsa el último día (o el mismo otra vez si es solo uno).',
    registered: 'Ya registrado:', replaces: 'Si guardas, se sustituye.',
    removeDays: (n: number) => (n === 1 ? 'Quitar este día' : `Quitar estos ${n} días`),
    type: 'Tipo', duration: 'Duración', description: 'Descripción (opcional)', saving: 'Guardando…', weekendOnly: 'Solo has marcado fin de semana: no hay nada que dar de alta.',
  },
  tutorial: {
    title: 'Tutorial', subtitle: 'Cómo dejar Cuadra funcionando y vincular un proyecto',
    body: (
      <>
        <section className="card">
          <h2>1. Conecta Jira</h2>
          <ol>
            <li>Entra en <a href="https://id.atlassian.com/manage-profile/security/api-tokens" target="_blank" rel="noreferrer">tus API tokens de Atlassian</a>.</li>
            <li>Pulsa <strong>Create API token</strong> (sin scopes), ponle de nombre «Cuadra» y elige la caducidad.</li>
            <li>Copia el token y pégalo en <Link to="/configuracion">Configuración → Jira</Link> junto a tu email.</li>
          </ol>
        </section>
        <section className="card">
          <h2>2. Configura tu jornada y tus días libres</h2>
          <p>Revisa la jornada normal, añade los periodos de 7 horas (julio, agosto, Navidad) y carga festivos y vacaciones.</p>
        </section>
        <section className="card">
          <h2>3. Vincula cada proyecto con el sitio donde imputas</h2>
          <p>Lo importante es <strong>dónde registras las horas</strong>, que puede no ser el Jira del proyecto del cliente.</p>
          <div className="scroll"><table>
            <thead><tr><th>Si imputas en…</th><th>Elige</th><th>Pega</th></tr></thead>
            <tbody>
              <tr><td>Tarjetas de un board concreto</td><td>Board</td><td>La URL del board, p. ej. <code>…/projects/L4FADS/boards/6042</code></td></tr>
              <tr><td>Cualquier tarjeta de un proyecto Jira</td><td>Proyecto Jira completo</td><td>La clave, p. ej. <code>L4FADS</code></td></tr>
              <tr><td>Una sola tarjeta («Logueo horas»)</td><td>Incidencia concreta</td><td>La clave, p. ej. <code>AHS2-1</code></td></tr>
              <tr><td>Una épica y sus tarjetas</td><td>Épica</td><td>La clave de la épica</td></tr>
              <tr><td>Un filtro más fino</td><td>Consulta JQL</td><td>La consulta, sin <code>ORDER BY</code></td></tr>
            </tbody>
          </table></div>
          <p><strong>Dos boards en un mismo proyecto Jira</strong> (por ejemplo, SICAS 2.0 y SICAS Legado): crea dos proyectos en Cuadra y da a cada uno su board.</p>
          <p>Si una tarjeta encaja en varios orígenes gana el más concreto: incidencia, épica, JQL, board y, por último, proyecto. Las subtareas heredan el proyecto de su tarjeta padre.</p>
        </section>
        <section className="card">
          <h2>4. Define las fases</h2>
          <p>Indica desde cuándo tienes cada porcentaje (puedes poner la fecha real de inicio, aunque sea de hace meses). Si te cambian la asignación, usa <strong>Cambiar asignación desde hoy</strong> o añade una fase: lo anterior se sigue calculando con su porcentaje.</p>
        </section>
        <section className="card">
          <h2>5. Cómo leer la planificación</h2>
          <ul>
            <li><span className="badge ok">En margen</span> no superas las horas asignadas.</li>
            <li><span className="badge over">Excedido</span> has metido más horas de las asignadas.</li>
            <li><span className="badge under">Muy por debajo</span> llevas bastante menos de lo que tocaba.</li>
            <li><strong>Recomendado</strong> parte de tu asignación y mueve horas hacia los proyectos que van por detrás.</li>
            <li><strong>Interno</strong> son las horas en tarjetas que no pertenecen a ningún proyecto activo.</li>
          </ul>
          <p>Pulsa <strong>Recargar desde Jira</strong> después de imputar o corregir horas.</p>
        </section>
      </>
    ),
  },
}

export type Dictionary = typeof es
export default es
