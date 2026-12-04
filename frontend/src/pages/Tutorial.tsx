import { t } from '../i18n'
import { Page } from '../ui'

export default function Tutorial() {
  return <Page title={t.tutorial.title} subtitle={t.tutorial.subtitle}>{t.tutorial.body}</Page>
}
