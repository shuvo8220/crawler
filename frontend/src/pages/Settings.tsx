import { useState, useEffect } from 'react'
import { api } from '@/api/client'
import { useToast } from '@/components/Toast'
import Button from '@/components/Button'
import Card from '@/components/Card'
import { Input, Textarea, Select } from '@/components/Input'
import styles from './Settings.module.scss'

const CURRENCIES = ['USD','EUR','GBP','BDT','AED','SAR','TRY','INR','PKR','EGP'].map((c) => ({ value: c, label: c }))

export default function Settings() {
  const { toast } = useToast()
  const [loading, setLoading] = useState(false)
  const [saving, setSaving] = useState(false)
  const [form, setForm] = useState({
    company_name: '',
    niche: '',
    target_market: 'Global',
    target_cities: '',
    currency: 'USD',
    origin: '',
    default_language: 'en',
    translation_languages: 'bn, ar',
    extra_prompt_context: '',
    do_not_translate: 'BSTI, FSSAI, NPOP',
  })

  useEffect(() => {
    setLoading(true)
    api.get('/config/blog-settings').then((r) => {
      const d = r.data.settings
      setForm({
        company_name: d.company_name || '',
        niche: d.niche || '',
        target_market: d.target_market || 'Global',
        target_cities: (d.target_cities || []).join(', '),
        currency: d.currency || 'USD',
        origin: d.origin || '',
        default_language: d.default_language || 'en',
        translation_languages: (d.translation_languages || ['bn']).join(', '),
        extra_prompt_context: d.extra_prompt_context || '',
        do_not_translate: (d.do_not_translate || []).join(', '),
      })
    }).catch(() => {}).finally(() => setLoading(false))
  }, [])

  function set(key: string, val: string) {
    setForm((f) => ({ ...f, [key]: val }))
  }

  async function handleSave(e: React.FormEvent) {
    e.preventDefault()
    setSaving(true)
    try {
      const payload = {
        company_name: form.company_name,
        niche: form.niche,
        target_market: form.target_market,
        target_cities: form.target_cities.split(',').map((s) => s.trim()).filter(Boolean),
        currency: form.currency,
        origin: form.origin,
        default_language: form.default_language,
        translation_languages: form.translation_languages.split(',').map((s) => s.trim()).filter(Boolean),
        extra_prompt_context: form.extra_prompt_context,
        do_not_translate: form.do_not_translate.split(',').map((s) => s.trim()).filter(Boolean),
      }
      await api.post('/config/blog-settings', payload)
      toast('Settings saved', 'success')
    } catch (err: any) {
      toast(err.message, 'error')
    } finally {
      setSaving(false)
    }
  }

  if (loading) return <div className={styles.loading}>Loading settings…</div>

  return (
    <div className={styles.page}>
      <form onSubmit={handleSave} className={styles.form}>
        <div className={styles.section}>
          <h2 className={styles.sectionTitle}>Brand & Market</h2>
          <Card>
            <div className={styles.fields}>
              <Input label="Company Name" placeholder="Your brand name" value={form.company_name} onChange={(e) => set('company_name', e.target.value)} />
              <Input label="Niche" placeholder="e.g. organic spices from Kerala, India" value={form.niche} onChange={(e) => set('niche', e.target.value)} />
              <div className={styles.row}>
                <Input label="Target Market" placeholder="e.g. Bangladesh, Germany" value={form.target_market} onChange={(e) => set('target_market', e.target.value)} />
                <Select label="Currency" value={form.currency} onChange={(e) => set('currency', e.target.value)} options={CURRENCIES} />
              </div>
              <Input label="Origin" placeholder="e.g. Kerala, India" value={form.origin} onChange={(e) => set('origin', e.target.value)} />
              <Input label="Target Cities" placeholder="Dhaka, Chittagong, Sylhet" value={form.target_cities} onChange={(e) => set('target_cities', e.target.value)} hint="Comma-separated" />
            </div>
          </Card>
        </div>

        <div className={styles.section}>
          <h2 className={styles.sectionTitle}>Language & Translation</h2>
          <Card>
            <div className={styles.fields}>
              <Input label="Default Language" placeholder="en" value={form.default_language} onChange={(e) => set('default_language', e.target.value)} hint="ISO 639-1 code (e.g. en, ar, fr)" />
              <Input label="Translation Languages" placeholder="bn, ar, fr" value={form.translation_languages} onChange={(e) => set('translation_languages', e.target.value)} hint="Comma-separated language codes" />
              <Input label="Do Not Translate" placeholder="BSTI, FSSAI, NPOP" value={form.do_not_translate} onChange={(e) => set('do_not_translate', e.target.value)} hint="Terms to keep as-is in translations" />
            </div>
          </Card>
        </div>

        <div className={styles.section}>
          <h2 className={styles.sectionTitle}>Prompt Context</h2>
          <Card>
            <Textarea
              label="Extra Prompt Context"
              placeholder="Additional context injected into all AI prompts. E.g. 'Focus on health benefits and organic certification.'"
              value={form.extra_prompt_context}
              onChange={(e) => set('extra_prompt_context', e.target.value)}
              rows={4}
            />
          </Card>
        </div>

        <div className={styles.actions}>
          <Button type="submit" loading={saving} size="lg">
            {saving ? 'Saving…' : 'Save Settings'}
          </Button>
        </div>
      </form>
    </div>
  )
}
