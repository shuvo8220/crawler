import { useState, useEffect } from 'react'
import { translateApi, type Language, type ChunkResult } from '@/api/client'
import { useToast } from '@/components/Toast'
import Button from '@/components/Button'
import Card from '@/components/Card'
import Badge from '@/components/Badge'
import { Textarea, Select, Input } from '@/components/Input'
import styles from './Translate.module.scss'

type InputMode = 'paste' | 'url'

export default function Translate() {
  const { toast } = useToast()
  const [inputMode, setInputMode] = useState<InputMode>('paste')
  const [content, setContent] = useState('')
  const [url, setUrl] = useState('')
  const [title, setTitle] = useState('')
  const [targetLang, setTargetLang] = useState('ar')
  const [langs, setLangs] = useState<Language[]>([])
  const [highTraffic, setHighTraffic] = useState<string[]>([])
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<{
    translated: string; chunks: ChunkResult[]; source: string
    source_url: string | null; target_lang_display: string
    char_count_original: number; char_count_translated: number
    model: string; translated_at: string; total_chunks: number
  } | null>(null)
  const [activeChunk, setActiveChunk] = useState<number | null>(null)

  useEffect(() => {
    translateApi.languages().then((r) => {
      setLangs(r.data.supported_languages)
      setHighTraffic(r.data.high_traffic)
    }).catch(() => {})
  }, [])

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    setLoading(true)
    setResult(null)
    try {
      const req: any = { target_lang: targetLang, title }
      if (inputMode === 'paste') req.content = content
      else req.url = url
      const r = await translateApi.translate(req)
      setResult(r.data)
      setActiveChunk(null)
      toast(`Translated into ${r.data.target_lang_display}`, 'success')
    } catch (err: any) {
      toast(err.message, 'error')
    } finally {
      setLoading(false)
    }
  }

  function copyResult() {
    if (!result) return
    navigator.clipboard.writeText(result.translated)
    toast('Copied to clipboard', 'success')
  }

  const langOptions = langs.map((l) => ({ value: l.code, label: `${l.name} (${l.native})` }))
  const htLangs = langs.filter((l) => highTraffic.includes(l.code))

  return (
    <div className={styles.page}>
      <div className={styles.grid}>
        {/* Left: form */}
        <div className={styles.formCol}>
          <Card>
            <form onSubmit={handleSubmit} className={styles.form}>
              {/* Input mode tabs */}
              <div className={styles.tabs}>
                <button type="button" className={`${styles.tab} ${inputMode === 'paste' ? styles.tabActive : ''}`} onClick={() => setInputMode('paste')}>Paste Text</button>
                <button type="button" className={`${styles.tab} ${inputMode === 'url' ? styles.tabActive : ''}`} onClick={() => setInputMode('url')}>From URL</button>
              </div>

              {inputMode === 'paste' ? (
                <Textarea
                  label="Content"
                  placeholder="Paste your markdown or plain text here…"
                  value={content}
                  onChange={(e) => setContent(e.target.value)}
                  rows={10}
                  required
                />
              ) : (
                <Input
                  label="URL"
                  type="url"
                  placeholder="https://example.com/blog/post"
                  value={url}
                  onChange={(e) => setUrl(e.target.value)}
                  hint="Query params are stripped automatically"
                  required
                />
              )}

              <Input
                label="Title (optional)"
                placeholder="Article title for better context"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
              />

              {/* High-traffic quick picks */}
              <div className={styles.quickLangs}>
                <span className={styles.quickLabel}>Quick pick:</span>
                {htLangs.map((l) => (
                  <button
                    key={l.code}
                    type="button"
                    className={`${styles.langChip} ${targetLang === l.code ? styles.langChipActive : ''}`}
                    onClick={() => setTargetLang(l.code)}
                  >
                    {l.code.toUpperCase()}
                  </button>
                ))}
              </div>

              <Select
                label="Target Language"
                value={targetLang}
                onChange={(e) => setTargetLang(e.target.value)}
                options={langOptions}
              />

              <Button type="submit" loading={loading} size="lg" style={{ width: '100%' }}>
                {loading ? 'Translating…' : 'Translate'}
              </Button>
            </form>
          </Card>
        </div>

        {/* Right: result */}
        <div className={styles.resultCol}>
          {!result ? (
            <div className={styles.placeholder}>
              <span className={styles.placeholderIcon}>⟳</span>
              <p>Translation will appear here</p>
            </div>
          ) : (
            <div className={styles.resultWrap}>
              {/* Meta bar */}
              <div className={styles.resultMeta}>
                <Badge label={result.target_lang_display} variant="default" />
                <span className={styles.metaSep}>·</span>
                <span>{result.total_chunks} chunk{result.total_chunks !== 1 ? 's' : ''}</span>
                <span className={styles.metaSep}>·</span>
                <span>{result.char_count_original.toLocaleString()} → {result.char_count_translated.toLocaleString()} chars</span>
                <span className={styles.metaSep}>·</span>
                <span className="mono" style={{ fontSize: '0.7rem' }}>{result.model}</span>
                <Button variant="ghost" size="sm" onClick={copyResult} style={{ marginLeft: 'auto' }}>Copy</Button>
              </div>

              {/* Chunk tabs (if multiple) */}
              {result.chunks.length > 1 && (
                <div className={styles.chunkTabs}>
                  <button className={`${styles.chunkTab} ${activeChunk === null ? styles.chunkTabActive : ''}`} onClick={() => setActiveChunk(null)}>All</button>
                  {result.chunks.map((c) => (
                    <button key={c.chunk_id} className={`${styles.chunkTab} ${activeChunk === c.index ? styles.chunkTabActive : ''}`} onClick={() => setActiveChunk(c.index)}>
                      #{c.index + 1} <span className={styles.chunkId}>{c.chunk_id}</span>
                    </button>
                  ))}
                </div>
              )}

              {/* Content */}
              <Card padding="md">
                <pre className={styles.resultText}>
                  {activeChunk !== null
                    ? result.chunks[activeChunk]?.translated
                    : result.translated}
                </pre>
              </Card>

              <div className={styles.resultFooter}>
                <span>Source: {result.source}{result.source_url ? ` — ${result.source_url}` : ''}</span>
                <span>{new Date(result.translated_at).toLocaleString()}</span>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
