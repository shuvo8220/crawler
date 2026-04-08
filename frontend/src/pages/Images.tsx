import { useState, useEffect } from 'react'
import { imagesApi } from '@/api/client'
import { Input } from '@/components/Input'
import styles from './Images.module.scss'

export default function Images() {
  const [items, setItems] = useState<{ domain: string; filename: string; size_bytes: number; url: string }[]>([])
  const [filtered, setFiltered] = useState(items)
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(true)
  const [selected, setSelected] = useState<string | null>(null)

  useEffect(() => {
    imagesApi.all().then((r) => { setItems(r.data.items); setFiltered(r.data.items) }).catch(() => {}).finally(() => setLoading(false))
  }, [])

  useEffect(() => {
    const q = search.toLowerCase()
    setFiltered(q ? items.filter((i) => i.filename.toLowerCase().includes(q) || i.domain.toLowerCase().includes(q)) : items)
  }, [search, items])

  const imgSrc = (url: string) => `/api${url}`

  return (
    <div className={styles.page}>
      <div className={styles.toolbar}>
        <span className={styles.count}>{filtered.length} image{filtered.length !== 1 ? 's' : ''}</span>
        <Input placeholder="Search by filename or domain…" value={search} onChange={(e) => setSearch(e.target.value)} style={{ maxWidth: 280 }} />
      </div>

      {loading ? (
        <div className={styles.loading}>Loading…</div>
      ) : filtered.length === 0 ? (
        <div className={styles.empty}>
          <span className={styles.emptyIcon}>⬚</span>
          <p>No images found.</p>
          <p className={styles.emptyHint}>Run a scrape job with image or hybrid mode.</p>
        </div>
      ) : (
        <div className={styles.grid}>
          {filtered.map((img, i) => (
            <div key={i} className={styles.imgCard} onClick={() => setSelected(selected === img.url ? null : img.url)}>
              <div className={styles.imgWrap}>
                <img src={imgSrc(img.url)} alt={img.filename} loading="lazy" onError={(e) => { (e.target as HTMLImageElement).style.display = 'none' }} />
              </div>
              <div className={styles.imgMeta}>
                <span className={styles.imgName}>{img.filename}</span>
                <span className={styles.imgSize}>{(img.size_bytes / 1024).toFixed(1)}kb</span>
              </div>
              <span className={styles.imgDomain}>{img.domain}</span>
            </div>
          ))}
        </div>
      )}

      {/* Lightbox */}
      {selected && (
        <div className={styles.lightbox} onClick={() => setSelected(null)}>
          <img src={imgSrc(selected)} alt="" />
        </div>
      )}
    </div>
  )
}
