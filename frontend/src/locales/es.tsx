import { Link } from 'react-router-dom'

const plural = (n: number, one: string, many: string) => `${n.toLocaleString('es-ES')} ${n === 1 ? one : many}`

const es = {
  languageName: 'Español',
  locale: 'es-ES',
  common: {
    save: 'Guardar', saved: 'Guardado.', cancel: 'Cancelar', close: 'Cerrar', add: 'Añadir', remove: 'Quitar', edit: 'Editar', delete: 'Borrar',
    loading: 'Cargando…', from: 'Desde', to: 'Hasta', project: 'Proyecto', total: 'Total', previous: 'Anterior', next: 'Siguiente',
    assigned: 'Asignado', logged: 'Imputado', excess: 'Exceso', status: 'Estado', realVsAssigned: 'Real vs. asignado', language: 'Idioma',
    internal: 'Interno / sin asignación', outside: 'Interno / fuera de asignación', finished: '(finalizado)',
  },
  status: { ok: 'En margen', over: 'Excedido', under: 'Muy por debajo', none: 'Sin asignación' },
  bar: (logged: string, target: string) => `${logged} de ${target}`,
  nav: {
    daily: 'Día a día', management: 'Gestión', utilities: 'Utilidades', calendar: 'Calendario', settings: 'Ajustes', planning: 'Planificación', reports: 'Informes', projects: 'Proyectos',
    allocations: 'Asignaciones', attendance: 'Fichajes', telework: 'Teletrabajo', history: 'Histórico', config: 'Configuración', tutorial: 'Tutorial', logout: 'Cerrar sesión',
  },
  login: {
    enter: 'Introduce tu contraseña', first: 'Primera vez: crea tu contraseña (mínimo 8 caracteres)', password: 'Contraseña',
    repeat: 'Repite la contraseña', mismatch: 'Las contraseñas no coinciden', submit: 'Entrar', create: 'Crear y entrar',
  },
  attendance: {
    title: 'Fichajes',
    subtitle: 'Sube el PDF mensual «Resumen de tiempo trabajado» de Sesame (puedes elegir varios meses a la vez). Cada mes queda como borrador hasta que lo valides.',
    notPdf: 'No es un PDF.',
    drop: { title: 'Suelta los PDF para cargarlos', hint: 'Resúmenes mensuales de Sesame. Se leen en tu ordenador.', rejectTitle: 'Solo se admiten PDF', rejectHint: 'Lo que arrastras no es un PDF.' },
    upload: 'Subir PDFs', reading: 'Leyendo PDFs…', none: 'Todavía no has cargado ningún mes.',
    status: { draft: 'Borrador', validated: 'Validado' }, update: 'Actualización de un mes validado',
    period: (from: string, to: string) => `Del ${from} al ${to}`, generated: (at: string) => `PDF generado el ${at}`,
    worked: 'Trabajado', theoretical: 'Teórico', of: (h: string) => `de ${h} teóricas`, balance: 'Saldo del periodo', accumulated: 'Saldo acumulado del año',
    unreliable: (adjusted: string) => `No fiable: el mes sigue abierto. Ajustado: ${adjusted}`,
    balanceHelp: 'Trabajado menos teórico', accumulatedHelp: 'Saldo del año hasta este mes', workedDays: 'días trabajados', noAbsences: 'Sin vacaciones, festivos ni huelga',
    chips: { vacations: (n: number) => `${n} de vacaciones`, holidays: (n: number) => `${n} festivos`, strikes: (n: number) => (n === 1 ? '1 de huelga' : `${n} de huelga`), open: (n: number) => (n === 1 ? '1 abierto' : `${n} abiertos`) },
    daysTitle: 'Días',
    openDays: (n: number) => (n === 1 ? '1 día todavía abierto, sin contar' : `${n} días todavía abiertos, sin contar`),
    workMode: 'Presencial / teletrabajo', onsite: 'Presencial', telework: 'Teletrabajo', possible: 'Posible teletrabajo',
    discard: 'Descartar', validate: 'Validar', validateAll: (n: number) => `Validar los ${n} meses`,
    loadedMany: (n: number, replaces: number) => `${n} meses cargados como borrador.` + (replaces ? (replaces === 1 ? ' Uno sustituirá a un mes ya validado cuando lo valides.' : ` ${replaces} sustituirán a meses ya validados cuando los valides.`) : ''),
    olderThanValidated: (month: string) => `${month} cargado como borrador, pero este PDF es anterior al mes que ya validaste. Si lo validas, sustituirá datos más recientes: comprueba que es el archivo correcto.`,
    loaded: (month: string, replaces: boolean) => (replaces ? `${month} cargado como borrador; sustituirá al mes validado cuando lo valides.` : `${month} cargado como borrador.`),
    ignored: (month: string) => `Ya había un borrador más reciente de ${month}: se conserva ese.`,
    day: 'Día', clock: 'Entrada / salida', mode: 'Modo', split: 'Reparto', noLabel: 'Sin tipo',
    kinds: { holiday: 'Festivo', vacation: 'Vacaciones', company_day: 'Día de la empresa', strike: 'Huelga' }, open: 'Abierto',
    modes: { onsite: 'Presencial', web: 'Web', other: 'Otro' }, classes: { telework: 'teletrabajo', onsite: 'presencial', unknown: 'sin clasificar' },
    deleteTitle: (month: string) => `¿Borrar ${month}?`, deleteText: 'Se borra el mes validado y sus días. Podrás volver a cargar el PDF.',
    guide: {
      title: 'Cómo descargar el PDF de Sesame', button: 'Cómo descargar el PDF', close: 'Cerrar',
      intro: 'Es opcional. Sirve para comprobar tus vacaciones y festivos, comparar lo fichado con Jira y controlar el teletrabajo. El PDF se lee en tu ordenador; tu nombre y tu DNI no se guardan.',
      imageAlt: 'Pantalla Mis fichajes de Sesame con cuatro recuadros numerados: el menú, las flechas del mes, la vista mensual y el icono de descarga',
      steps: [
        <>En Sesame entra en <strong>Mis fichajes</strong> (menú de la izquierda).</>,
        <>Elige el mes con las <strong>flechas</strong>.</>,
        <>Pon la vista <strong>Mensual</strong>.</>,
        <>Pulsa el <strong>icono de descarga</strong> de arriba a la derecha y elige el PDF «Resumen de tiempo trabajado».</>,
        <>En <strong>Fichajes</strong> de Cuadra pulsa <strong>Subir PDFs</strong> y elige uno o varios PDFs. Cada mes queda como borrador.</>,
        <>Revisa el mes: puedes corregir un día, elegir qué hacer con las diferencias con tu calendario y ver cada semana frente a Jira. Después pulsa <strong>Validar</strong>.</>,
      ],
      after: (
        <>
          <p>Al validar, los festivos, vacaciones y días de la empresa del PDF pasan al calendario con una cadena azul: están vinculados con Sesame. Si descargas otra vez un mes ya validado, se compara y solo lo cambias si lo validas. También puedes editar un día de un mes validado: te lo pregunta antes.</p>
          <p>Con los meses validados, la página <Link to="/teletrabajo">Teletrabajo</Link> calcula tu porcentaje en una ventana móvil frente al objetivo (lo defines en <Link to="/configuracion/teletrabajo">Configuración → Teletrabajo</Link>), y Planificación te dice cómo repartir hoy entre presencial y teletrabajo sin pasar de tu jornada.</p>
        </>
      ),
    },
    startLabel: 'Entrada', endLabel: 'Salida', durationLabel: 'Duración',
    staleNotice: 'Ese mes ha cambiado desde otra pantalla (se ha vuelto a importar o descartar). Se ha recargado; tus últimos cambios no se han guardado.',
    tooBig: (mb: number) => `El PDF pesa demasiado (máximo ${mb} MB). Un resumen mensual suele pesar mucho menos.`, emptyMonth: 'Sin cargar', yearLabel: 'Año', yearAskTitle: 'No encuentro el año', yearAskText: (file: string) => `«${file}» no dice de qué año es. Indícalo para poder cargarlo.`, yearConfirm: 'Cargar', yearSkip: 'Omitir', yearSkipped: 'Omitido: faltaba indicar el año.',
    onsiteTip: (h: string) => `Presencial: ${h} trabajadas en la oficina`, teleworkTip: (h: string, possible: string) => `Teletrabajo: ${h}` + (possible !== '0m' ? ` + ${possible} por confirmar (cuenta como teletrabajo)` : ''), percentTip: (p: number) => `Teletrabajo: ${p} % del tiempo trabajado del mes`,
    unclassifiedBadge: (n: number) => (n === 1 ? '1 día sin clasificar' : `${n} días sin clasificar`),
    unclassifiedTitle: (n: number) => (n === 1 ? '1 día con horas pero sin modo ni fichajes.' : `${n} días con horas pero sin modo ni fichajes.`),
    unclassifiedHelp: 'No cuentan como presencial ni como teletrabajo, así que no cambian ningún porcentaje. Pulsa Editar en el día para indicar cómo se trabajó.',
    toConfirm: 'Por confirmar', clickToSwitch: 'Clic: cambiar entre presencial y teletrabajo', dragHelp: 'Arrastra los extremos de una barra (con Shift, de minuto en minuto), usa las flechas del teclado o escribe la hora exacta. Un clic en la barra cambia su tipo.', unclassified: 'Sin clasificar', manualSplit: 'Reparto manual', clockIns: 'Fichajes', legendHelp: 'Cada fila es un fichaje: cambia su tipo con los botones. La barra de arriba muestra el día frente a la jornada teórica (la línea).', pendingBadge: (n: number) => (n === 1 ? '1 día por confirmar' : `${n} días por confirmar`),
    pendingTitle: (n: number) => (n === 1 ? '1 día con posible teletrabajo.' : `${n} días con posible teletrabajo.`),
    pendingHelp: 'Estaban en modo Web sin tipo de fichaje y cuentan como teletrabajo hasta que confirmes si lo fueron.',
    allPendingTelework: 'Marcar todos como teletrabajo', allPendingOnsite: 'Marcar todos como presencial',
    allTelework: 'Todo teletrabajo', allOnsite: 'Todo presencial', teleworkTooMuch: 'El teletrabajo no puede superar lo trabajado.',
    wasPending: 'Este día estaba por confirmar: revisa el reparto. Al guardar queda confirmado.',
    editValidatedTitle: 'Este mes ya está validado',
    editValidatedText: 'Vas a habilitar la edición de un mes que ya validaste. Los cambios se aplican al momento: si cambias el tipo de un día, el calendario se actualiza, y el teletrabajo se recalcula. ¿Seguro que quieres habilitarla?',
    editValidatedConfirm: 'Sí, habilitar',
    enableEdit: 'Habilitar edición', finishEdit: 'Terminar edición',
    editEnabledNote: 'Edición habilitada: los cambios se guardan al momento. Pulsa «Terminar edición» cuando acabes.',
    enableEditHint: 'Habilita la edición del mes para confirmarlos.',
    kindLabel: 'Tipo de día', edited: 'Editado a mano',
    calendarTitle: 'Diferencias con tu calendario',
    calendarHelp: (same: number) => `Al validar se aplica lo elegido en cada día. ${same === 1 ? '1 día coincide y queda vinculado' : `${same} días coinciden y quedan vinculados`} con el PDF.`,
    pdfSays: (kind: string) => `El PDF dice: ${kind}`, calendarHas: (kind: string) => `Tu calendario: ${kind}`,
    jiraTitle: 'Fichado frente a Jira',
    jiraHelp: (worked: string, jira: string) => `Fichado ${worked} y en Jira ${jira} este mes. Un día en ámbar tiene horas distintas en cada sitio.`,
    week: 'Semana del', difference: 'Jira − fichado', noRow: 'sin fila',
    changesTitle: (n: number) => (n === 1 ? '1 día cambia respecto al mes validado' : `${n} días cambian respecto al mes validado`),
    missing: (months: string) => `Faltan los PDFs de: ${months}.`,
    unknownTitle: 'Tipos de fichaje sin clasificar',
    unknownHelp: 'Sesame llama a estos tipos de otra forma que no reconozco. Dime una vez si cuentan como teletrabajo o como presencial y lo recordaré.',
    unknownRow: (label: string, n: number) => `«${label}» (${n === 1 ? '1 tramo' : `${n} tramos`})`,
    asTelework: 'Es teletrabajo', asOnsite: 'Es presencial',
  },
  telework: {
    period: {
      title: 'Análisis por periodo', help: 'Mira el teletrabajo de una semana, un mes, un trimestre o unas fechas a tu elección. Cuenta solo los meses validados.',
      modes: { week: 'Semana', month: 'Mes', quarter: 'Trimestre', year: 'Año', custom: 'Personalizado' }, today: 'Hoy', from: 'Desde', to: 'Hasta',
      quarter: (q: number, y: number) => `T${q} ${y}`, quarterShort: (q: number) => `T${q}`, jump: 'Ir a otro periodo', pickDay: 'Cualquier día de la semana', invalid: 'La fecha de fin no puede ser anterior a la de inicio.',
      empty: 'No hay meses validados en este periodo.', percent: 'Teletrabajo del periodo', targetHint: 'de la fase de ese periodo',
      targetWeighted: 'media de las fases del periodo',
      targetMark: 'Objetivo de la fase de cada tramo',
      tips: {
        percent: {
          lead: 'Qué parte de tus horas trabajadas fue teletrabajo.',
          points: [
            { term: 'Confirmado', text: 'solo el teletrabajo que consta en los fichajes.' },
            { term: 'Con el posible', text: 'suma los fichajes Web sin tipo (casa u oficina), que cuentan como teletrabajo hasta que los confirmes en Fichajes. Es la cifra grande y la que se compara con el objetivo.' },
            { term: 'Color', text: 'verde si no pasa del objetivo; ámbar o rojo si lo supera.' },
          ],
          foot: 'Si no hay días por confirmar, las dos cifras coinciden.',
        },
        target: 'Porcentaje de teletrabajo que te corresponde según la fase vigente (Configuración → Teletrabajo).',
        targetWeighted: {
          lead: 'Objetivo medio: el periodo cruza fases con porcentajes distintos.',
          points: [
            { term: 'Cada día', text: 'se mide contra la fase que regía ese día.' },
            { term: 'Ponderado', text: 'las fases pesan según las horas trabajadas en cada una.' },
          ],
          foot: 'El desglose por fases está más abajo.',
        },
        onsite: 'Horas trabajadas en la oficina o con el cliente en el periodo.',
        telework: 'Horas de teletrabajo del periodo: las confirmadas más las posibles (días sin clasificar, que cuentan como teletrabajo por prudencia).',
        worked: 'Horas realmente trabajadas según los fichajes validados; no cuentan festivos ni vacaciones.',
      },
      segmentsTitle: 'Objetivo por fases', segmentsHelp: 'Cada tramo se mide contra el porcentaje que tenías entonces. «Permitido» es lo que ese porcentaje te dejaba teletrabajar en las horas del tramo; «Usado» lo que teletrabajaste.',
      segPhase: 'Objetivo', segPeriod: 'Días con trabajo', segLimit: 'Permitido', segUsed: 'Usado', byDefault: 'por defecto (sin fase configurada)',
      daysHint: (days: number, tele: number) => `${days} días trabajados · ${tele} con teletrabajo`,
      chartTitle: { day: 'Por día', week: 'Por semana', month: 'Por mes' }, views: { hours: 'Horas', percent: 'Porcentaje' }, slice: 'Tramo',
    },
    title: 'Teletrabajo', subtitle: 'Porcentaje de tus horas trabajadas en casa, en una ventana móvil alrededor de hoy. Cuenta solo los meses validados.',
    noData: 'Todavía no hay meses validados que cubran la ventana. Importa y valida tus fichajes para ver el porcentaje.',
    missing: (months: string) => `Faltan fichajes de: ${months}. Se calcula con lo que hay.`,
    percent: 'Teletrabajo hasta ayer', range: (confirmed: string, all: string) => `${confirmed} % confirmado · ${all} % con el posible`,
    target: 'Objetivo', window: (months: number, from: string, to: string) => `Ventana de ${months} meses: del ${from} al ${to}`,
    limit: 'Límite de la ventana', ofTotal: (total: string) => `de ${total} de la ventana`,
    used: 'Teletrabajo usado', usedHint: (confirmed: string, possible: string) => `${confirmed} confirmado + ${possible} posible`,
    leftTitle: 'Te queda', over: 'Te has pasado', remaining: (h: string) => `quedan ${h} de jornada en la ventana`,
    barTitle: 'Usado frente al límite', farBelow: 'Estás muy por debajo del objetivo de teletrabajo.',
    possibleNote: 'El posible teletrabajo (modo Web sin tipo de fichaje) cuenta como teletrabajo salvo que edites el día al revisar el mes.',
    today: 'Hoy', todaySplit: (onsite: string, telework: string) => `${onsite} presencial · ${telework} teletrabajo`, noWorkToday: 'Hoy no es un día laborable.',
    phases: 'Fases del objetivo', open: 'abierta', months: (n: number) => (n === 1 ? '1 mes' : `${n} meses`), windowTitle: 'Ventana (meses)',
    defaultPhase: 'No has definido ninguna fase: se usa un 30 % con una ventana de 3 meses. Añade una para cambiarlo.',
    pendingAlert: (n: number) => (n === 1 ? 'Hay 1 día por confirmar: cuenta como teletrabajo hasta que digas si lo fue.' : `Hay ${n} días por confirmar: cuentan como teletrabajo hasta que digas si lo fueron.`), confirmNow: 'Confirmar en Fichajes',
    configHint: 'El objetivo, la ventana y los márgenes se cambian en Configuración.', configure: 'Ir a Configuración',
    phasesHelp: 'Una fase nueva sin fin cierra la anterior si seguía abierta. Sin fin, vale hasta que otra la cierre. Una fase con fin no puede quedar dentro de una abierta: acota antes la abierta con Editar.',
    thresholds: 'Márgenes', thresholdsHelp: 'Verde hasta el objetivo, ámbar hasta el margen, rojo por encima. El aviso de «muy por debajo» solo salta con objetivos altos.',
    amberMargin: 'Margen ámbar (puntos)', lowTarget: 'Avisar por debajo si el objetivo supera (%)', lowGap: 'y está por debajo (puntos)',
    addPhase: 'Añadir fase',
    fieldHelp: {
      from: 'Desde: primer día en que rige este porcentaje.',
      to: 'Hasta: último día; vacío = sigue abierta. Una fase nueva cierra la abierta anterior.',
      target: 'Objetivo: porcentaje máximo de tus horas que puedes teletrabajar mientras rige la fase.',
      window: 'Ventana: meses sobre los que se calcula el cumplimiento (la fecha de hoy en el centro).',
    },
    tips: {
      percent: {
        lead: 'Teletrabajo sobre las horas trabajadas en la ventana, hasta ayer.',
        points: [
          { term: 'Confirmado', text: 'solo el teletrabajo que consta en los fichajes.' },
          { term: 'Con el posible', text: 'suma los fichajes Web sin tipo, que cuentan como teletrabajo hasta que los confirmes en Fichajes.' },
          { term: 'Referencia', text: 'cada día pasado se compara con el objetivo de su fase, no solo con el de hoy.' },
        ],
      },
      target: 'Porcentaje que te corresponde hoy según tu fase vigente; es el que se usa para lo que queda de ventana.',
      limit: {
        lead: 'Horas de teletrabajo que permite la ventana entera.',
        points: [
          { term: 'Ya trabajado', text: 'contra el objetivo de su fase.' },
          { term: 'Lo que queda', text: 'contra el objetivo de hoy.' },
        ],
      },
      used: 'Horas de teletrabajo ya hechas en la ventana (confirmadas más posibles).',
      left: 'Límite menos usado: lo que aún puedes teletrabajar, o lo que te has pasado.',
    },
    againstAverage: (p: number) => `frente al ${p} % medio de sus fases`,
    cardTitle: 'Teletrabajo hoy', details: 'Ver detalle', exceeded: (h: string) => `Te has pasado ${h} del límite: hoy, presencial.`,
    margin: 'Tienes margen de sobra: hoy puedes hacerlo todo en casa.', left: (h: string) => `Te quedan ${h} de teletrabajo en la ventana.`,
    cardDetail: { today: 'Hoy', ofDay: (p: number) => `${p} % de la jornada`, windowProgress: 'Tu ventana de teletrabajo' },
  },
  sync: {
    title: 'Leyendo Jira',
    phases: { idle: '', connect: 'Conectando', search: 'Buscando incidencias con horas tuyas', worklogs: 'Leyendo horas', classify: 'Asignando a proyectos', save: 'Guardando' },
    progress: (done: number, total: number) => `${done} de ${total} incidencias`,
    found: (issues: number, worklogs: number) => `${issues} incidencias · ${worklogs} registros de horas hasta ahora`,
    elapsed: (time: string) => `Llevas ${time}`,
    remaining: (time: string) => `Quedan unos ${time}`,
    estimating: 'Calculando el tiempo restante…',
    cancel: 'Cancelar', cancelling: 'Cancelando…',
    cancelled: 'Lectura cancelada. Las horas guardadas siguen como estaban.',
  },
  planning: {
    title: 'Planificación',
    week: (from: string, to: string) => `Semana del ${from} al ${to}`,
    previousWeek: 'Semana anterior', nextWeek: 'Semana siguiente', today: 'Hoy',
    reading: 'Leyendo Jira…', reload: '⟳ Recargar desde Jira',
    start: <>Para empezar, <Link to="/configuracion/jira">conecta Jira</Link> y <Link to="/proyectos">crea tus proyectos</Link>. El <Link to="/tutorial">tutorial</Link> lo explica paso a paso.</>,
    lastSync: (at: string) => `Última lectura de Jira: ${at}`, neverSynced: 'Todavía no se han leído horas de Jira.',
    ofWorkday: (h: string) => `de ${h} de jornada`,
    kpis: {
      week: 'Semana', weekTip: {
        lead: 'Lo que has imputado en Jira esta semana frente a tu jornada.',
        points: [
          { term: 'Imputado', text: 'horas registradas en Jira de lunes a hoy.' },
          { term: 'Por imputar', text: 'lo que falta para completar la jornada de la semana.' },
          { term: 'Atrasado', text: 'lo que ya deberías haber imputado en los días pasados; hoy no cuenta.' },
        ],
        foot: 'Pulsa para ver el día a día.',
      },
      toLog: 'Por imputar', late: 'Atrasado', split: 'Proyectos e internas',
      splitTip: {
        lead: 'Cómo se reparten tus horas imputadas esta semana.',
        points: [
          { term: 'Proyectos', text: 'horas de tus proyectos activos.' },
          { term: 'Interno', text: 'horas que no pertenecen a ningún proyecto (fuera de asignación).' },
        ],
        foot: 'Pulsa para ver las tarjetas de Jira.',
      },
      projects: 'Proyectos', allocation: 'Asignación',
      allocationTip: {
        lead: 'Horas que te recomiendo dedicar a tus proyectos esta semana.',
        points: [
          { term: 'Recomendadas', text: 'según la asignación de cada proyecto y lo que llevas acumulado.' },
          { term: 'Te faltan', text: 'lo que te falta (o te sobra) frente a la asignación acumulada hasta hoy.' },
          { term: 'Sin horas extra', text: 'la recomendación cabe siempre dentro de la jornada.' },
        ],
        foot: 'Pulsa para ver el reparto por proyecto.',
      },
      recommendedWeek: 'recomendadas esta semana', balanceMissing: (h: string) => `Te faltan ${h} acumuladas`, balanceExtra: (h: string) => `Llevas ${h} de más`, balanceEven: 'Vas al día con la asignación',
      telework: 'Teletrabajo hoy', teleworkTip: {
        lead: 'Cómo repartir la jornada de hoy sin pasarte del objetivo de teletrabajo.',
        points: [
          { term: 'Presencial', text: 'horas de hoy en la oficina (verde).' },
          { term: 'Teletrabajo', text: 'horas de hoy en casa (azul).' },
          { term: 'Quedan', text: 'teletrabajo que aún puedes hacer en la ventana móvil; si te pasas, hoy toca presencial.' },
        ],
        foot: 'Pulsa para ver el detalle.',
      },
      onsite: 'Presencial', remote: 'Teletrabajo', teleworkLeft: (h: string) => `Quedan ${h} de teletrabajo en la ventana`, teleworkOver: (h: string) => `Te has pasado ${h} del límite`, teleworkOff: 'Hoy no es día laborable',
      info: 'Qué es esto', vsJornada: 'vs jornada', vsSesame: 'vs Sesame',
      balanceTipBoth: {
        lead: 'Dos balances en uno.',
        points: [
          { term: 'Violeta', text: 'tus horas de Jira del año frente a la jornada teórica.' },
          { term: 'Cian', text: 'lo imputado en Jira frente a lo fichado en Sesame (meses validados).' },
          { term: 'Negativo', text: 'faltan horas por imputar.' },
        ],
        foot: 'Pulsa para ver el desglose por meses, los días desajustados y ajustar.',
      },
      balance: 'Balance', balanceTip: {
        lead: 'Tus horas de Jira en lo que va de año frente a tu jornada teórica.',
        points: [
          { term: 'Positivo', text: 'llevas horas de más.' },
          { term: 'Negativo', text: 'llevas horas de menos: faltan por imputar.' },
          { term: 'Hoy', text: 'no cuenta.' },
        ],
        foot: 'Pulsa para ver el desglose por meses y ajustar.',
      },
      mismatches: (n: number) => n === 0 ? 'Todo cuadra' : `${n} ${n === 1 ? 'día desajustado' : 'días desajustados'}`, ofTheory: (logged: string, capacity: string) => `${logged} de ${capacity}`,
    },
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
    quickAmounts: 'Importes rápidos', amount: 'Horas', reason: 'Motivo (opcional)', reasonExample: 'Mal imputado en Jira, completo en Sesame',
    save: 'Guardar', remove: 'Quitar ajuste', cancel: 'Cancelar', invalid: 'Horas no válidas. Ejemplos: 4h 10m, 4:10, -45m',
    help: 'En positivo compensa horas que trabajaste y no están en Jira; con «-» resta horas imputadas de más. Jira no se modifica.',
    includes: (h: string) => `Incluye ${h} de ajustes manuales.`,
  },
  balanceDialog: {
    title: 'Balance de jornada', jiraTitle: 'Jira frente a la jornada', sesameTitle: 'Jira frente a Sesame',
    adjusting: (month: string, series: string) => `Ajustar ${month} · ${series}`, jiraName: 'Jira', sesameName: 'Sesame',
    optSquare: 'Cuadrar el mes', optSquareHint: 'Deja la diferencia de este mes a cero',
    optMatch: (other: string) => `Igualar con ${other}`, optMatchHint: (other: string) => `Deja este mes con la misma diferencia que ${other}`,
    optCopy: (other: string) => `Mismo ajuste que ${other}`, optCopyHint: (other: string) => `Copia el ajuste ya guardado en ${other}`,
    vsJornada: 'Jira menos la jornada teórica', vsSesame: 'Jira menos lo fichado en Sesame', noSesame: 'Sin fichajes validados de este mes',
  },
  sesameCheck: {
    title: 'Jira frente a Sesame',
    help: 'Compara lo que fichaste en Sesame (meses validados) con lo que imputaste en Jira, día a día. Es un cálculo aparte del balance de jornada.',
    sesame: 'Sesame', sesameHint: 'horas fichadas', jira: 'Jira', jiraHint: 'horas imputadas', balance: 'Balance', difference: 'Diferencia',
    even: 'Jira y Sesame cuadran.', missing: (h: string) => `Te faltan ${h} por imputar en Jira.`, extra: (h: string) => `Tienes ${h} de más en Jira.`,
    mismatchTitle: (n: number) => n === 0 ? 'Días desajustados' : `Días desajustados (${n})`,
    threshold: (m: number) => `Se marcan los días con más de ${m} min de diferencia.`, changeThreshold: 'Cambiar umbral',
    noMismatch: 'Todos los días cuadran con ese umbral.',
    seeAttendance: 'Ver en Fichajes', openClockwork: 'Abrir Clockwork', all: (n: number) => `Ver los ${n} días`, fewer: 'Ver menos',
    clockworkHint: 'Añade el enlace a tu hoja de tiempos de Clockwork para abrirla desde cada día.', configure: 'Configurar',
    period: (n: number, first: string) => `Solo cuentan los meses validados: ${n} ${n === 1 ? 'mes' : 'meses'}, desde ${first}. Hoy no cuenta.`,
    adjustHelp: 'En positivo compensa horas fichadas que no se imputan en Jira (pausas, formación…); con «-» resta. Jira y Sesame no se modifican. Es independiente del ajuste del balance de jornada.',
    reasonExample: 'Formación no imputable',
  },
  kpiDetail: {
    day: 'Día', workday: 'Jornada', difference: 'Diferencia', noWork: 'No laborable', notYet: 'aún no ha pasado',
    weekHelp: 'Todas tus horas de Jira de la semana (proyectos e internas) frente a tu jornada de cada día. Las horas de más de un día compensan las que faltan en otro.',
    allocationHelp: 'Horas que te recomiendo dedicar a cada proyecto esta semana, según su asignación y lo que llevas acumulado, y cuánto te falta o te sobra frente a lo acumulado hasta ahora.',
    lateResult: (h: string) => `Atrasado sin imputar: ${h}.`,
    lateNone: 'No vas atrasado: has imputado al menos tu jornada de los días pasados.',
    toLogResult: (h: string) => `Por imputar: ${h}.`,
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
    kpis: {
      logged: 'Imputado', toLog: 'Por imputar', missingToAssigned: 'Falta hasta lo asignado', projects: 'Proyectos', split: 'Proyectos e internas', assigned: 'Asignado a proyectos',
      ofAssigned: (h: string) => `de ${h} asignadas hasta ayer`,
      states: 'Estado de los proyectos', projectsCount: (n: number): string => (n === 1 ? 'proyecto' : 'proyectos'), noProjects: 'Sin proyectos en este periodo.',
      loggedTip: {
        lead: 'Horas imputadas en Jira frente a tu jornada del periodo.',
        points: [
          { term: 'Jornada', text: 'las horas laborables del periodo, sin festivos ni vacaciones.' },
          { term: 'Imputado', text: 'todo lo registrado en Jira, de proyectos y de internas.' },
          { term: 'Por imputar', text: 'lo que falta para igualar la jornada; si el periodo ya pasó, es lo que quedó sin imputar.' },
        ],
      },
      splitTip: {
        lead: 'Cómo se reparte lo imputado.',
        points: [
          { term: 'Proyectos', text: 'horas de los proyectos que gestionas aquí.' },
          { term: 'Internas', text: 'horas que no encajan en ningún proyecto (fuera de asignación). Abajo ves su desglose.' },
        ],
      },
      assignedTip: {
        lead: 'Lo imputado a proyectos frente a lo que les correspondía.',
        points: [
          { term: 'Asignado hasta ayer', text: 'horas que te tocaban según el porcentaje de cada proyecto, contadas hasta el día anterior.' },
          { term: 'Sin internas', text: 'no incluye las horas internas.' },
          { term: 'Color', text: 'rojo si te has pasado de lo asignado.' },
        ],
      },
      statesTip: {
        lead: 'Cuántos proyectos hay en cada estado.',
        points: [
          { term: 'En margen', text: 'dentro de lo asignado.' },
          { term: 'Excedido', text: 'has imputado más de lo asignado.' },
          { term: 'Muy por debajo', text: 'vas muy por detrás de lo asignado.' },
          { term: 'Sin asignación', text: 'el proyecto no tiene horas asignadas en el periodo.' },
        ],
      },
    },
  },
  update: {
    title: 'Hay una versión nueva', available: (version: string, installed: string) => `Cuadra ${version} está disponible (tienes la ${installed}).`,
    notes: 'Novedades', new: 'Nueva', installedShort: 'Instalada', availableShort: 'Disponible',
    backupNote: 'Antes de actualizar se hace una copia de seguridad de tus datos.', install: 'Actualizar', later: 'Recordármelo más tarde', never: 'No actualizar y no recordármelo',
    screen: {
      title: 'Actualizando Cuadra',
      steps: { download: 'Descargar la versión', verify: 'Comprobar la firma', prepare: 'Preparar los archivos', backup: 'Copia de seguridad de tus datos', replace: 'Instalar la versión nueva', start: 'Arrancar Cuadra' },
      downloaded: (done: string, total: string) => `${done} de ${total} MB`, remaining: (time: string) => `quedan unos ${time}`,
      seconds: (n: number) => `${n} s`, minutes: (n: number) => `${n} min`, ready: 'Listo. Abriendo Cuadra…',
      keepOpen: 'No cierres esta ventana: Cuadra se reinicia sola al terminar. Tus datos no se tocan.',
    },
    failed: 'No se ha podido actualizar',
    failedDetail: (detail: string) => `${detail}. Sigues con la versión anterior y tus datos no se han tocado. Hay más detalle en data/update.log.`,
    timeout: 'La nueva versión no ha respondido a tiempo',
    bell: {
      label: 'Actualización disponible', version: (version: string) => `Versión ${version}`, panelTitle: 'Notificaciones', go: 'Ver actualización',
      aria: (n: number) => `Tienes ${n} ${n === 1 ? 'notificación' : 'notificaciones'}`,
      text: (version: string, installed: string) => `Cuadra ${version} está lista (tienes la ${installed}).`,
    },
    tab: {
      title: 'Actualizaciones', development: 'Es una versión de desarrollo: no comprueba actualizaciones.',
      installedLabel: 'Versión instalada', channel: { prod: 'Estable', test: 'Canal de pruebas', dev: 'Desarrollo' },
      notConfigured: 'Esta instalación no tiene configurada la comprobación de actualizaciones.',
      lastFailed: (detail: string) => `El último intento de actualizar falló: ${detail}. Hay más detalle en data/update.log.`,
      checkOnStart: 'Buscar actualizaciones al abrir', checkOnStartHelp: 'Cuadra mira si hay una versión nueva cada vez que se abre.',
      dismissed: (version: string) => `Descartaste la versión ${version}: el aviso al abrir no vuelve a salir para ella, pero la búsqueda manual sí la ofrece.`,
      check: 'Buscar actualizaciones', checking: 'Buscando…', upToDate: 'Tienes la última versión.',
    },
  },
  config: {
    title: 'Configuración',
    tabs: { jira: 'Jira', workday: 'Jornada', days: 'Festivos y vacaciones', planning: 'Planificación', telework: 'Teletrabajo', preferences: 'Preferencias', updates: 'Actualizaciones', transfer: 'Exportar e importar', security: 'Seguridad' },
    transfer: {
      exportTitle: 'Exportar', exportHelp: 'Guarda en un archivo tus ajustes, proyectos, calendario, teletrabajo, fichajes y horas de Jira para llevarlos a otro equipo. La contraseña de acceso no se incluye.',
      password: 'Contraseña del archivo (opcional)', passwordSet: 'El token de Jira y los enlaces personales irán cifrados con esta contraseña. Apúntala: sin ella no se pueden recuperar.', passwordEmpty: 'Sin contraseña, el archivo no lleva el token de Jira ni los enlaces personales: tendrás que escribirlos de nuevo.',
      export: 'Exportar', exporting: 'Exportando…', exported: 'Archivo exportado, con los secretos cifrados.', exportedNoSecrets: 'Archivo exportado, sin los secretos.',
      importTitle: 'Importar', importHelp: 'Elige un archivo exportado desde Cuadra. Antes de cambiar nada verás qué trae.', file: 'Archivo exportado',
      fileInfo: (name: string, date: string, version: string) => `${name} · exportado el ${date}${version ? ` con la versión ${version}` : ''}`,
      filePassword: 'Contraseña del archivo', check: 'Comprobar', passwordOk: 'Contraseña correcta', passwordBad: 'Contraseña incorrecta', secretsLocked: 'El archivo lleva el token de Jira y enlaces personales cifrados. Escribe su contraseña para traerlos; sin ella se importa todo lo demás.', secretsOpen: 'La contraseña es correcta: se traerán también el token de Jira y los enlaces personales.',
      what: 'Qué', inFile: 'En el archivo', here: 'Ahora aquí', wouldAdd: 'Se añadiría', wouldReplace: 'Quedaría',
      rows: { projects: 'Proyectos', special_periods: 'Periodos de jornada reducida', days_off: 'Días de calendario', telework_phases: 'Fases de teletrabajo', attendance_months: 'Meses de fichajes', worklogs: 'Horas de Jira', settings: 'Ajustes' },
      mode: 'Cómo importar', modes: { merge: 'Fusionar', replace: 'Reemplazar' },
      modesHelp: { merge: 'Añade lo que no existe aquí y deja lo que ya tienes tal cual. Nada se sobrescribe.', replace: 'Sustituye todo lo de este equipo por lo del archivo. Antes se hace una copia de seguridad. Tu contraseña de acceso no cambia.' },
      import: 'Importar', importing: 'Importando…', confirmTitle: '¿Reemplazar los datos de este equipo?', confirmText: 'Se borrarán los proyectos, el calendario, el teletrabajo, los fichajes y las horas de Jira de este equipo y se sustituirán por los del archivo. Se guarda antes una copia de seguridad.', confirmReplace: 'Reemplazar',
      doneMerge: (n: number) => `Importado: ${n} elementos nuevos añadidos.`, doneReplace: (n: number) => `Importado: se han sustituido los datos por los del archivo (${n} elementos).`,
    },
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
    sesameCheck: {
      title: 'Comparación Jira y Sesame', threshold: 'Umbral de desajuste (minutos)',
      thresholdHelp: 'Un día se marca cuando Jira y Sesame difieren en más de estos minutos. Súbelo si te genera mucho ruido.',
      clockwork: 'Enlace a tu hoja de tiempos de Clockwork (opcional)',
      clockworkHelp: 'Se usa para abrir Clockwork desde cada día desajustado. Clockwork no admite filtrar por día en el enlace; se abre tu hoja y buscas el día. Se guarda solo en tu base de datos.',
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
  calendarView: {
    title: 'Calendario', subtitle: 'Festivos, vacaciones y ausencias de un vistazo. Pulsa un día para ver sus notas y lo que dice Sesame.',
    configure: 'Configurar días', pickDay: 'Pulsa un día para ver sus notas y lo vinculado con Sesame.',
    calendarSection: 'Calendario', sesameSection: 'Fichajes (Sesame)', notes: 'Notas', noNotes: 'Sin notas.', weekend: 'Fin de semana', workday: 'Día laborable sin marcar',
    reducedLegend: 'Jornada reducida', reducedDay: (name: string, hours: string) => `Jornada reducida: ${name} (${hours} al día)`,
    noPdf: 'Este mes no tiene el PDF cargado.', goAttendance: 'Ir a Fichajes', noRow: 'Sesame no tiene fichajes este día.', draft: 'Mes cargado como borrador: aún sin validar.',
    worked: 'Trabajado', theoretical: 'Teórico', clock: 'Entrada y salida',
  },
  calendar: {
    title: (year: number) => `Calendario ${year}`, previousYear: 'Año anterior', thisYear: 'Este año', nextYear: 'Año siguiente',
    help: 'Pulsa el primer día y después el último para dar de alta vacaciones, festivos o ausencias. Para un solo día, púlsalo dos veces. Los fines de semana no se cuentan.',
    kinds: { vacation: 'Vacaciones', holiday: 'Festivo', absence: 'Ausencia', compensation: 'Día de la empresa' }, linked: (provider: string) => `Vinculado con ${provider}`, linkedLegend: 'Vinculado con fichajes',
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
            <li>Copia el token y pégalo en <Link to="/configuracion/jira">Configuración → Jira</Link> junto a tu email.</li>
          </ol>
        </section>
        <section className="card">
          <h2>2. Configura tu jornada y tus días libres</h2>
          <p>Revisa la jornada normal y los periodos de 7 horas (julio, agosto, Navidad) en <Link to="/configuracion/jornada">Configuración → Jornada</Link>, y carga festivos y vacaciones en <Link to="/configuracion/dias">Configuración → Festivos y vacaciones</Link>.</p>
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
