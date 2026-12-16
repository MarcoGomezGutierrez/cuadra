import { t } from '../i18n'
import SesameGuide from '../SesameGuide'
import { Page } from '../ui'

export default function Tutorial() {
  return (
    <Page title={t.tutorial.title} subtitle={t.tutorial.subtitle}>
      {t.tutorial.body}
      <section className="card stack">
        <h2>6. {t.attendance.guide.title}</h2>
        <SesameGuide />
      </section>
    </Page>
  )
}
