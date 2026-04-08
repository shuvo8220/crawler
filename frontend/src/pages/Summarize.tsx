import { useState } from 'react'
import { summarizeApi } from '@/api/client'
import { useToast } from '@/components/Toast'
import Button from '@/components/Button'
import Card from '@/components/Card'
import { Textarea, Input } from '@/components/Input'
import styles from './Summarize.module.scss'

type InputMode = 'paste' | 'url'

export default function Summarize() {
  const { toast } = useToast()
  const [inputMode, setInputMode] = useState<InputMode>('paste')
  const [content, setContent] = useState('')
  const [url, setUrl] = useState('')
  const [title, setTitle] = useState('')
  const [maxWords, setMaxWords] = useState(600)
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<{
    title: string; source: string; summary: string
    char_count_original: number; word_count_summary: number
  } | null>(null)

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    setLoading(true)
    setResult(null)
    try {
      const req: any = { title, max_words: maxWords }
      if (inputMode === 'paste') req.content = content
      else req.url = url
      const r = await summarizeApi.summarize(req)
      setResult(r.data)
      toast('Summary generated', 'success')
    } catch (err: any) {
      toast(err.message, 'error')
    } finally {
      setLoading(false)
    }
  }

  function copy() {
    if (!result) return
    navigator.clipboard.writeText(result.summary)
    toast('Copied', 'success')
  }

  return (
    <div className={styles.page}>
      <div className={styles.grid}>
        <Card>
          <form onSubmit={handleSubmit} className={styles.form}>
            <div className={styles.tabs}>
              <button type="button" className={`${styles.tab} ${inputMode === 'paste' ? styles.tabActive : ''}`} onClick={() => setInputMode('paste')}>Paste Text</button>
              <button type="button" className={`${styles.tab} ${inputMode === 'url' ? styles.tabActive : ''}`} onClick={() => setInputMode('url')}>From URL</button>
            </div>

            {inputMode === 'paste' ? (
              <Textarea label="Content" placeholder="Paste your content here…" value={content} onChange={(e) => setContent(e.target.value)} rows={10} required />
            ) : (
              <Input label="URL" type="url" placeholder="https://example.com/article" value={url} onChange={(e) => setUrl(e.target.value)} required />
            )}

            <Input label="Title (optional)" placeholder="Article title" value={title} onChange={(e) => setTitle(e.target.value)} />

            <div className={styles.wordRow}>
              <label className={styles.wordLabel}>Max words: <strong>{maxWords}</strong></label>
              <input type="range" min={100} max={1500} step={50} value={maxWords} onChange={(e) => setMaxWords(Number(e.target.value))} className={styles.slider} />
            </div>

            <Button type="submit" loading={loading} size="lg" style={{ width: '100%' }}>
              {loading ? 'Summarizing…' : 'Summarize'}
            </Button>
          </form>
        </Card>

        <div className={styles.resultCol}>
          {!result ? (
            <div className={styles.placeholder}>
              <span className={styles.placeholderIcon}>≡</span>
              <p>Summary will appear here</p>
            </div>
          ) : (
            <div className={styles.resultWrap}>
              <div className={styles.resultMeta}>
                <span className={styles.resultTitle}>{result.title || 'Summary'}</span>
                <div className={styles.metaRight}>
                  <span>{result.word_count_summary} words</span>
                  <span>·</span>
                  <span>{result.char_count_original.toLocaleString()} chars in</span>
                  <Button variant="ghost" size="sm" onClick={copy}>Copy</Button>
                </div>
              </div>
              <Card padding="md">
                <p className={styles.summaryText}>{result.summary}</p>
              </Card>
              <div className={styles.sourceTag}>Source: {result.source}</div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
