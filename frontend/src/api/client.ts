import axios from 'axios'

export const api = axios.create({
  baseURL: '/api',
  timeout: 60_000,
  headers: { 'Content-Type': 'application/json' },
})

api.interceptors.response.use(
  (r) => r,
  (err) => {
    const msg =
      err.response?.data?.detail ||
      err.response?.data?.error ||
      err.message ||
      'Unknown error'
    return Promise.reject(new Error(String(msg)))
  }
)

// ── Types ─────────────────────────────────────────────────────────

export interface ScrapeRequest {
  url: string
  max_pages: number
  mode: 'text' | 'image' | 'hybrid' | 'blog'
  translate: boolean
  translate_lang: string
  use_fast_model: boolean
}

export interface ScrapeJob {
  job_id: string
  status: 'queued' | 'running' | 'done' | 'error'
  url: string
  domain: string
  mode: string
  translate: boolean
  translate_lang: string
  translate_lang_display: string
  model: string
  pages_crawled: number
  started_at: string
  finished_at: string | null
  duration_s: number | null
  error: string | null
}

export interface TranslateRequest {
  content?: string
  url?: string
  target_lang: string
  title?: string
}

export interface ChunkResult {
  chunk_id: string
  index: number
  char_count: number
  translated: string
}

export interface TranslateResponse {
  title: string
  source: string
  source_url: string | null
  target_lang: string
  target_lang_display: string
  model: string
  translated: string
  chunks: ChunkResult[]
  total_chunks: number
  char_count_original: number
  char_count_translated: number
  translated_at: string
}

export interface SummarizeRequest {
  content?: string
  url?: string
  title?: string
  max_words?: number
}

export interface SummarizeResponse {
  title: string
  source: string
  summary: string
  char_count_original: number
  word_count_summary: number
}

export interface BlogItem {
  file: string
  path: string
  title?: string
  url?: string
  date?: string
  language?: string
  domain: string
  size_chars: number
  word_count?: number
  excerpt?: string
  lang_code?: string
  content_type?: string  // 'blogs' | 'text' | 'summarized' | 'translated'
  generated?: string
}

export interface DomainSummary {
  domain: string
  total_pages: number
  blogs: number
  text_pages: number
  summarized: number
  translated: number
}

export interface BlogContent {
  file: string
  domain: string
  content_type: string
  title: string
  content: string
  size_chars: number
}

export interface Language {
  code: string
  name: string
  native: string
  script: string
}

// ── API calls ─────────────────────────────────────────────────────

export const scrapeApi = {
  start: (req: ScrapeRequest) => api.post<{ job_id: string; message: string; model: string }>('/scrape', req),
  jobs: () => api.get<{ total: number; jobs: Record<string, ScrapeJob> }>('/scrape/jobs'),
  job: (id: string) => api.get<ScrapeJob>(`/scrape/jobs/${id}`),
}

export const translateApi = {
  translate: (req: TranslateRequest) => api.post<TranslateResponse>('/translate', req),
  languages: () => api.get<{ total: number; high_traffic: string[]; supported_languages: Language[] }>('/translate/languages'),
}

export const summarizeApi = {
  summarize: (req: SummarizeRequest) => api.post<SummarizeResponse>('/summarize', req),
}

export const blogsApi = {
  all: (domain?: string, content_type?: string) =>
    api.get<{ total: number; items: BlogItem[] }>('/blogs', {
      params: { ...(domain ? { domain } : {}), ...(content_type ? { content_type } : {}) },
    }),
  summarized: (domain?: string) =>
    api.get<{ total: number; items: BlogItem[] }>('/blogs/summarized', { params: domain ? { domain } : {} }),
  translated: (domain?: string) =>
    api.get<{ total: number; items: BlogItem[] }>('/blogs/translated', { params: domain ? { domain } : {} }),
  domains: () =>
    api.get<DomainSummary[]>('/blogs/domains'),
  byDomain: (domain: string) =>
    api.get<{ total: number; items: BlogItem[] }>(`/blogs/${domain}`),
  content: (path: string) =>
    api.get<BlogContent>('/blogs/content', { params: { path } }),
}

export const imagesApi = {
  all: (domain?: string) => api.get<{ total: number; items: { domain: string; filename: string; size_bytes: number; url: string }[] }>('/images', { params: domain ? { domain } : {} }),
}

export const healthApi = {
  check: () => api.get<{ status: string; version: string; model: string; api_key_configured: boolean }>('/health'),
}
