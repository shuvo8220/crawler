import { Routes, Route } from 'react-router-dom'
import Layout from './components/Layout'
import Dashboard from './pages/Dashboard'
import Scrape from './pages/Scrape'
import Translate from './pages/Translate'
import Summarize from './pages/Summarize'
import Blogs from './pages/Blogs'
import Images from './pages/Images'
import Settings from './pages/Settings'

export default function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/"          element={<Dashboard />} />
        <Route path="/scrape"    element={<Scrape />} />
        <Route path="/translate" element={<Translate />} />
        <Route path="/summarize" element={<Summarize />} />
        <Route path="/blogs"     element={<Blogs />} />
        <Route path="/images"    element={<Images />} />
        <Route path="/settings"  element={<Settings />} />
      </Routes>
    </Layout>
  )
}
