import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { healthApi, scrapeApi, blogsApi, imagesApi } from '@/api/client'
import Card from '@/components/Card'
import Badge from '@/components/Badge'
import styles from './Dashboard.module.scss'

interface Stats {
  blogs: number
  translated: number
  summarized: number
  images: number
  jobs: number
  jobsDone: number
}

export default function Dashboard() {
  const [health, setHealth] = useState<{ status: string; version: string; model: string; api_key_configured: boolean } | null>(null)
  const [stats, setStats] = useState<Stats>({ blogs: 0, translated: 0, summarized: 0, images: 0, jobs: 0, jobsDone: 0 })
  const [recentJobs, setRecentJobs] = useState<any[]>([])

  useEffect(() => {
    healthApi.check().then((r) => setHealth(r.data)).catch(() => {})
    blogsApi.all().then((r) => setStats((s) => ({ ...s, blogs: r.data.total }))).catch(() => {})
    blogsApi.translated().then((r) => setStats((s) => ({ ...s, translated: r.data.total }))).catch(() => {})
    blogsApi.summarized().then((r) => setStats((s) => ({ ...s, summarized: r.data.total }))).catch(() => {})
    imagesApi.all().then((r) => setStats((s) => ({ ...s, images: r.data.total }))).catch(() => {})
    scrapeApi.jobs().then((r) => {
      const jobs = Object.values(r.data.jobs)
      setStats((s) => ({ ...s, jobs: jobs.length, jobsDone: jobs.filter((j: any) => j.status === 'done').length }))
      setRecentJobs(jobs.slice(-5).reverse())
    }).catch(() => {})
  }, [])

  const statusVariant = (s: string) =>
    s === 'done' ? 'success' : s === 'error' ? 'error' : s === 'running' ? 'running' : 'info'

  return (
    <div className={styles.page}>
      {/* Status bar */}
      <div className={styles.statusBar}>
        <div className={styles.statusItem}>
          <span className={styles.statusDot} data-ok={health?.status === 'ok'} />
          <span>{health ? `API ${health.status === 'ok' ? 'Online' : 'Offline'}` : 'Connecting…'}</span>
        </div>
        {health && (
          <>
            <span className={styles.sep}>·</span>
            <span>v{health.version}</span>
            <span className={styles.sep}>·</span>
            <span className={styles.model}>{health.model}</span>
            <span className={styles.sep}>·</span>
            <Badge label={health.api_key_configured ? 'Key OK' : 'No API Key'} variant={health.api_key_configured ? 'success' : 'error'} />
          </>
        )}
      </div>

      {/* Stat cards */}
      <div className={styles.statsGrid}>
        {[
          { label: 'Blogs Crawled',  value: stats.blogs,      to: '/blogs',     icon: '▤' },
          { label: 'Translated',     value: stats.translated, to: '/blogs',     icon: '⟳' },
          { label: 'Summarized',     value: stats.summarized, to: '/blogs',     icon: '≡' },
          { label: 'Images Saved',   value: stats.images,     to: '/images',    icon: '⬚' },
          { label: 'Scrape Jobs',    value: stats.jobs,       to: '/scrape',    icon: '⬡' },
          { label: 'Jobs Done',      value: stats.jobsDone,   to: '/scrape',    icon: '✓' },
        ].map((s) => (
          <Link to={s.to} key={s.label} className={styles.statCard}>
            <span className={styles.statIcon}>{s.icon}</span>
            <span className={styles.statValue}>{s.value}</span>
            <span className={styles.statLabel}>{s.label}</span>
          </Link>
        ))}
      </div>

      {/* Quick actions */}
      <div className={styles.section}>
        <h2 className={styles.sectionTitle}>Quick Actions</h2>
        <div className={styles.actionsGrid}>
          {[
            { to: '/scrape',    icon: '⬡', title: 'Scrape a Site',    desc: 'Crawl any URL and extract text, images, or blog posts.' },
            { to: '/translate', icon: '⟳', title: 'Translate Content', desc: 'Paste text or a URL and translate to 23+ languages.' },
            { to: '/summarize', icon: '≡', title: 'Summarize',         desc: 'Generate a clean AI summary from any content.' },
            { to: '/settings',  icon: '⚙', title: 'Configure',         desc: 'Set SEO rules, target market, and language defaults.' },
          ].map((a) => (
            <Link to={a.to} key={a.to} className={styles.actionCard}>
              <span className={styles.actionIcon}>{a.icon}</span>
              <div>
                <div className={styles.actionTitle}>{a.title}</div>
                <div className={styles.actionDesc}>{a.desc}</div>
              </div>
            </Link>
          ))}
        </div>
      </div>

      {/* Recent jobs */}
      {recentJobs.length > 0 && (
        <div className={styles.section}>
          <h2 className={styles.sectionTitle}>Recent Jobs</h2>
          <Card padding="sm">
            <div className={styles.jobList}>
              {recentJobs.map((j) => (
                <div key={j.job_id} className={styles.jobRow}>
                  <div className={styles.jobInfo}>
                    <span className={styles.jobDomain}>{j.domain}</span>
                    <span className={styles.jobMeta}>{j.mode} · {j.pages_crawled} pages</span>
                  </div>
                  <div className={styles.jobRight}>
                    {j.duration_s && <span className={styles.jobDur}>{j.duration_s}s</span>}
                    <Badge label={j.status} variant={statusVariant(j.status)} dot={j.status === 'running'} />
                  </div>
                </div>
              ))}
            </div>
          </Card>
        </div>
      )}
    </div>
  )
}
