import { Link } from 'react-router-dom'
import { Page } from '../ui'

export default function Tutorial() {
  return (
    <Page title="Tutorial" subtitle="Cómo dejar Cuadra funcionando y vincular un proyecto">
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
    </Page>
  )
}
