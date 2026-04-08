import { useState, useEffect, useCallback } from 'react'
import { blogsApi, type BlogItem, type DomainSummary, type BlogContent } from '@/api/client'
import Badge from '@/components/Badge'
import { Input } from '@/components/Input'
import { useToast } from '@/components/Toast'
import styles from './Blogs.module.scss'

// ── Types ─────────────────────────────────────────────────────────
type ContentTab = 'all' | 'text' | 'blogs' | 'summarized' | 'translated'

const TABS: { key: ContentTab; label: string; icon: string }[] = [
  { key: 'all',        label: 'All',        icon: '◈' },
  { key: 'text',       label: 'Pages',      icon: '▤' },
  { key: 'blogs',      label: 'Blogs',      icon: '✦' },
  { key: 'summarized', label: 'Summaries',  icon: '≡' },
  { key: 'translated', label: 'Translated', icon: '⟳' },
]

const TYPE_BADGE: Record<string, { label: string; variant: 'default' | 'success' | 'info' | 'warning' }> = {
  text:       { label: 'Page',       variant: 'default' },
  blogs:      { label: 'Blog',       variant: 'success' },
  summarized: { label: 'Summary',    variant: 'warning' },
  translated: { label: 'Translated', variant: 'info'    },
}

function readingTime(chars: number) {
  const words = chars / 5
  const mins  = Math.ceil(words / 200)
  return `${mins} min read`
}

function formatSize(chars: number) {
  return chars >= 1000 ? `${(chars / 1000).toFixed(1)}k` : `${chars}`
}

// ── Sub-components ────────────────────────────────────────────────

function DomainSidebar({
  domains,
  active,
  onSelect,
}: {
  domains: DomainSummary[]
  active: string | null
  onSelect: (d: string | null) => void
}) {
  return (
    <aside className={styles.sidebar}>
      <div className={styles.sidebarHeader}>Domains</div>
      <button
        className={`${styles.domainItem} ${active === null ? styles.domainActive : ''}`}
        onClick={() => onSelect(null)}
      >
        <span className={styles.domainName}>All domains</span>
        <span className={styles.domainCount}>
          {domains.reduce((s, d) => s + d.total_pages, 0)}
        </span>
      </button>
      {domains.map((d) => (
        <button
          key={d.domain}
          className={`${styles.domainItem} ${active === d.domain ? styles.domainActive : ''}`}
          onClick={() => onSelect(d.domain)}
        >
          <div className={styles.domainInfo}>
            <span className={styles.domainName}>{d.domain.replace(/_/g, '.')}</span>
            <div className={styles.domainStats}>
              {d.text_pages > 0  && <span>{d.text_pages} pages</span>}
              {d.blogs > 0       && <span>{d.blogs} blogs</span>}
              {d.summarized > 0  && <span>{d.summarized} summ.</span>}
              {d.translated > 0  && <span>{d.translated} trans.</span>}
            </div>
          </div>
          <span className={styles.domainCount}>{d.total_pages}</span>
        </button>
      ))}
    </aside>
  )
}

function BlogCard({
  item,
  onClick,
  active,
}: {
  item: BlogItem
  onClick: () => void
  active: boolean
}) {
  const badge = TYPE_BADGE[item.content_type || 'text'] || TYPE_BADGE.text
  return (
    <article
      className={`${styles.card} ${active ? styles.cardActive : ''}`}
      onClick={onClick}
      role="button"
      tabIndex={0}
      onKeyDown={(e) => e.key === 'Enter' && onClick()}
    >
      <div className={styles.cardHeader}>
        <Badge label={badge.label} variant={badge.variant} />
        {item.lang_code && (
          <Badge label={item.lang_code.toUpperCase()} variant="info" />
        )}
        <span className={styles.cardDomain}>{item.domain.replace(/_/g, '.')}</span>
      </div>

      <h3 className={styles.cardTitle}>
        {item.title || item.file.replace(/\.md$/, '').replace(/_/g, ' ')}
      </h3>

      {item.excerpt && (
        <p className={styles.cardExcerpt}>{item.excerpt}</p>
      )}

      <div className={styles.cardFooter}>
        {item.date && <span>{item.date.slice(0, 10)}</span>}
        <span>{formatSize(item.size_chars)} chars</span>
        <span>{readingTime(item.size_chars)}</span>
        {item.word_count && <span>{item.word_count.toLocaleString()} words</span>}
      </div>
    </article>
  )
}

function ContentReader({
  item,
  onClose,
}: {
  item: BlogItem
  onClose: () => void
}) {
  const { toast } = useToast()
  const [content, setContent] = useState<BlogContent | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    setLoading(true)
    blogsApi.content(item.path)
      .then((r) => setContent(r.data))
      .catch((e) => toast(e.message, 'error'))
      .finally(() => setLoading(false))
  }, [item.path])

  function copy() {
    if (!content) return
    navigator.clipboard.writeText(content.content)
    toast('Copied to clipboard', 'success')
  }

  const badge = TYPE_BADGE[item.content_type || 'text'] || TYPE_BADGE.text

  return (
    <div className={styles.reader}>
      {/* Reader header */}
      <div className={styles.readerHeader}>
        <div className={styles.readerMeta}>
          <Badge label={badge.label} variant={badge.variant} />
          {item.lang_code && <Badge label={item.lang_code.toUpperCase()} variant="info" />}
          <span className={styles.readerDomain}>{item.domain.replace(/_/g, '.')}</span>
        </div>
        <div className={styles.readerActions}>
          {item.url && (
            <a
              href={item.url}
              target="_blank"
              rel="noreferrer"
              className={styles.readerBtn}
              title="Open original"
            >
              ↗
            </a>
          )}
          <button className={styles.readerBtn} onClick={copy} title="Copy markdown">
            ⎘
          </button>
          <button className={styles.readerClose} onClick={onClose} title="Close">
            ✕
          </button>
        </div>
      </div>

      {/* Title */}
      <div className={styles.readerTitle}>
        <h2>{content?.title || item.title || '—'}</h2>
        {item.url && (
          <a href={item.url} target="_blank" rel="noreferrer" className={styles.readerUrl}>
            {item.url}
          </a>
        )}
      </div>

      {/* Stats strip */}
      <div className={styles.readerStats}>
        {item.date && <span>📅 {item.date.slice(0, 10)}</span>}
        <span>📄 {formatSize(item.size_chars)} chars</span>
        <span>🕐 {readingTime(item.size_chars)}</span>
        {item.word_count && <span>📝 {item.word_count.toLocaleString()} words</span>}
        {item.language && <span>🌐 {item.language}</span>}
      </div>

      {/* Content */}
      <div className={styles.readerBody}>
        {loading ? (
          <div className={styles.readerLoading}>
            <span className={styles.spinner} />
            Loading content…
          </div>
        ) : (
          <pre className={styles.readerContent}>{content?.content}</pre>
        )}
      </div>
    </div>
  )
}

// ── Main page ─────────────────────────────────────────────────────

export default function Blogs() {
  const [tab, setTab]               = useState<ContentTab>('all')
  const [activeDomain, setActiveDomain] = useState<string | null>(null)
  const [domains, setDomains]       = useState<DomainSummary[]>([])
  const [items, setItems]           = useState<BlogItem[]>([])
  const [filtered, setFiltered]     = useState<BlogItem[]>([])
  const [search, setSearch]         = useState('')
  const [loading, setLoading]       = useState(false)
  const [selected, setSelected]     = useState<BlogItem | null>(null)
  const [sidebarOpen, setSidebarOpen] = useState(false)

  // Load domains once
  useEffect(() => {
    blogsApi.domains().then((r) => setDomains(r.data)).catch(() => {})
  }, [])

  // Load items when tab or domain changes
  const load = useCallback(async (t: ContentTab, domain: string | null) => {
    setLoading(true)
    setSelected(null)
    try {
      let r
      if (t === 'translated') {
        r = await blogsApi.translated(domain ?? undefined)
      } else if (t === 'summarized') {
        r = await blogsApi.summarized(domain ?? undefined)
      } else {
        const ct = t === 'all' ? undefined : t
        r = await blogsApi.all(domain ?? undefined, ct)
      }
      setItems(r.data.items)
    } catch {
      setItems([])
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { load(tab, activeDomain) }, [tab, activeDomain, load])

  // Client-side search filter
  useEffect(() => {
    const q = search.toLowerCase().trim()
    if (!q) { setFiltered(items); return }
    setFiltered(items.filter((i) =>
      (i.title || i.file).toLowerCase().includes(q) ||
      i.domain.toLowerCase().includes(q) ||
      (i.excerpt || '').toLowerCase().includes(q)
    ))
  }, [search, items])

  function handleDomainSelect(d: string | null) {
    setActiveDomain(d)
    setSidebarOpen(false)
  }

  const tabCounts: Partial<Record<ContentTab, number>> = {}
  if (domains.length) {
    const ds = activeDomain ? domains.filter((d) => d.domain === activeDomain) : domains
    tabCounts.text       = ds.reduce((s, d) => s + d.text_pages, 0)
    tabCounts.blogs      = ds.reduce((s, d) => s + d.blogs, 0)
    tabCounts.summarized = ds.reduce((s, d) => s + d.summarized, 0)
    tabCounts.translated = ds.reduce((s, d) => s + d.translated, 0)
    tabCounts.all        = (tabCounts.text || 0) + (tabCounts.blogs || 0)
  }

  return (
    <div className={styles.page}>
      {/* Mobile domain toggle */}
      <button className={styles.mobileToggle} onClick={() => setSidebarOpen(!sidebarOpen)}>
        {sidebarOpen ? '✕ Close' : `⬡ Domains (${domains.length})`}
      </button>

      <div className={styles.layout}>
        {/* Domain sidebar */}
        <div className={`${styles.sidebarWrap} ${sidebarOpen ? styles.sidebarVisible : ''}`}>
          <DomainSidebar
            domains={domains}
            active={activeDomain}
            onSelect={handleDomainSelect}
          />
        </div>

        {/* Main content */}
        <div className={styles.main}>
          {/* Toolbar */}
          <div className={styles.toolbar}>
            <div className={styles.tabs}>
              {TABS.map((t) => (
                <button
                  key={t.key}
                  className={`${styles.tab} ${tab === t.key ? styles.tabActive : ''}`}
                  onClick={() => setTab(t.key)}
                >
                  <span className={styles.tabIcon}>{t.icon}</span>
                  <span>{t.label}</span>
                  {tabCounts[t.key] !== undefined && tabCounts[t.key]! > 0 && (
                    <span className={styles.tabCount}>{tabCounts[t.key]}</span>
                  )}
                </button>
              ))}
            </div>

            <div className={styles.toolbarRight}>
              <Input
                placeholder="Search title, domain, content…"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                style={{ minWidth: 220 }}
              />
              <span className={styles.resultCount}>
                {filtered.length} result{filtered.length !== 1 ? 's' : ''}
              </span>
            </div>
          </div>

          {/* Content area */}
          <div className={`${styles.content} ${selected ? styles.contentSplit : ''}`}>
            {/* List panel */}
            <div className={styles.listPanel}>
              {loading ? (
                <div className={styles.stateBox}>
                  <span className={styles.spinner} />
                  <span>Loading…</span>
                </div>
              ) : filtered.length === 0 ? (
                <div className={styles.stateBox}>
                  <span className={styles.emptyIcon}>▤</span>
                  <p className={styles.emptyTitle}>No content found</p>
                  <p className={styles.emptyHint}>
                    {search
                      ? `No results for "${search}"`
                      : 'Run a scrape job to populate this view.'}
                  </p>
                </div>
              ) : (
                <div className={styles.grid}>
                  {filtered.map((item, i) => (
                    <BlogCard
                      key={`${item.domain}-${item.file}-${i}`}
                      item={item}
                      active={selected?.path === item.path}
                      onClick={() => setSelected(selected?.path === item.path ? null : item)}
                    />
                  ))}
                </div>
              )}
            </div>

            {/* Reader panel */}
            {selected && (
              <div className={styles.readerPanel}>
                <ContentReader item={selected} onClose={() => setSelected(null)} />
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
