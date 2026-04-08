import { useState, useEffect, useRef } from 'react'
import { scrapeApi, translateApi, type ScrapeJob, type Language } from '@/api/client'
import { useToast } from '@/components/Toast'
import Button from '@/components/Button'
import Card from '@/components/Card'
import Badge from '@/components/Badge'
import { Input, Select } from '@/components/Input'
import styles from './Scrape.module.scss'

const MODES = [
  { value: 'hybrid', label: 'Hybrid — text + images' },
  { value: 'text',   label: 'Text only' },
  { value: 'image',  label: 'Images only' },
  { value: 'blog',   label: 'Blog — full pipeline' },
]

export default function Scrape() {
  const { toast } = useToast()
  const [url, setUrl] = useState('')
  const [maxPages, setMaxPages] = useState(20)
  const [mode, setMode] = useState('hybrid')
  const [translate, setTranslate] = useState(false)
  const [translateLang, setTranslateLang] = useState('ar')
  const [fastModel, setFastModel] = useState(false)
  const [loading, setLoading] = useState(false)
  const [langs, setLangs] = useState<Language[]>([])
  const [jobs, setJobs] = useState<ScrapeJob[]>([])
  const [activeJobId, setActiveJobId] = useState<string | null>(null)
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null)

  useEffect(() => {
    translateApi.languages().then((r) => setLangs(r.data.supported_languages)).catch(() => {})
    loadJobs()
  }, [])

  // Poll active job
  useEffect(() => {
    if (!activeJobId) return
    pollRef.current = setInterval(async () => {
      try {
        const r = await scrapeApi.job(activeJobId)
        setJobs((prev) => prev.map((j) => j.job_id === activeJobId ? r.data : j))
        if (r.data.status === 'done' || r.data.status === 'error') {
          clearInterval(pollRef.current!)
          setActiveJobId(null)
          if (r.data.status === 'done') toast(`Done — ${r.data.pages_crawled} pages crawled`, 'success')
          else toast(`Job failed: ${r.data.error}`, 'error')
        }
      } catch {}
    }, 2000)
    return () => clearInterval(pollRef.current!)
  }, [activeJobId])

  async function loadJobs() {
    try {
      const r = await scrapeApi.jobs()
      setJobs(Object.values(r.data.jobs).reverse())
    } catch {}
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    if (!url.trim()) return
    setLoading(true)
    try {
      const r = await scrapeApi.start({ url: url.trim(), max_pages: maxPages, mode: mode as 'text' | 'image' | 'hybrid' | 'blog', translate, translate_lang: translateLang, use_fast_model: fastModel })
      toast(`Job started: ${r.data.job_id}`, 'success')
      setActiveJobId(r.data.job_id)
      await loadJobs()
    } catch (err: any) {
      toast(err.message, 'error')
    } finally {
      setLoading(false)
    }
  }

  const statusVariant = (s: string) =>
    s === 'done' ? 'success' : s === 'error' ? 'error' : s === 'running' ? 'running' : 'info'

  const langOptions = langs.map((l) => ({ value: l.code, label: `${l.name} (${l.native})` }))

  return (
    <div className={styles.page}>
      <div className={styles.grid}>
        {/* Form */}
        <Card>
          <form onSubmit={handleSubmit} className={styles.form}>
            <Input
              label="Target URL"
              type="url"
              placeholder="https://example.com"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              required
            />

            <div className={styles.row}>
              <Select
                label="Mode"
                value={mode}
                onChange={(e) => setMode(e.target.value)}
                options={MODES}
              />
              <Input
                label="Max Pages"
                type="number"
                min={1}
                max={500}
                value={maxPages}
                onChange={(e) => setMaxPages(Number(e.target.value))}
              />
            </div>

            {/* Toggles */}
            <div className={styles.toggleGroup}>
              <label className={styles.toggle}>
                <input type="checkbox" checked={translate} onChange={(e) => setTranslate(e.target.checked)} />
                <span className={styles.toggleTrack} />
                <span className={styles.toggleLabel}>Translate (blog mode)</span>
              </label>
              <label className={styles.toggle}>
                <input type="checkbox" checked={fastModel} onChange={(e) => setFastModel(e.target.checked)} />
                <span className={styles.toggleTrack} />
                <span className={styles.toggleLabel}>Use fast model</span>
              </label>
            </div>

            {translate && langOptions.length > 0 && (
              <Select
                label="Translate to"
                value={translateLang}
                onChange={(e) => setTranslateLang(e.target.value)}
                options={langOptions}
              />
            )}

            <Button type="submit" loading={loading} size="lg" style={{ width: '100%' }}>
              {loading ? 'Starting…' : 'Start Scrape'}
            </Button>
          </form>
        </Card>

        {/* Jobs */}
        <div className={styles.jobsPanel}>
          <div className={styles.jobsHeader}>
            <h2 className={styles.panelTitle}>Jobs</h2>
            <Button variant="ghost" size="sm" onClick={loadJobs}>Refresh</Button>
          </div>

          {jobs.length === 0 ? (
            <div className={styles.empty}>No jobs yet. Start a scrape above.</div>
          ) : (
            <div className={styles.jobCards}>
              {jobs.map((j) => (
                <div key={j.job_id} className={`${styles.jobCard} ${j.status === 'running' ? styles.jobRunning : ''}`}>
                  <div className={styles.jobTop}>
                    <span className={styles.jobDomain}>{j.domain}</span>
                    <Badge label={j.status} variant={statusVariant(j.status)} dot={j.status === 'running'} />
                  </div>
                  <div className={styles.jobMeta}>
                    <span>{j.mode}</span>
                    <span>·</span>
                    <span>{j.pages_crawled} pages</span>
                    {j.duration_s && <><span>·</span><span>{j.duration_s}s</span></>}
                    {j.translate && <><span>·</span><span>{j.translate_lang_display}</span></>}
                  </div>
                  {j.error && <div className={styles.jobError}>{j.error}</div>}
                  <div className={styles.jobId}>
                    <span className="mono">{j.job_id}</span>
                    <span>{j.started_at ? new Date(j.started_at).toLocaleTimeString() : ''}</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
