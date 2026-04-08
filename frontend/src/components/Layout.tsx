import React, { useState } from 'react'
import { NavLink, useLocation } from 'react-router-dom'
import styles from './Layout.module.scss'

const NAV = [
  { to: '/',          label: 'Dashboard',  icon: '◈' },
  { to: '/scrape',    label: 'Scrape',     icon: '⬡' },
  { to: '/translate', label: 'Translate',  icon: '⟳' },
  { to: '/summarize', label: 'Summarize',  icon: '≡' },
  { to: '/blogs',     label: 'Blogs',      icon: '▤' },
  { to: '/images',    label: 'Images',     icon: '⬚' },
  { to: '/settings',  label: 'Settings',   icon: '⚙' },
]

export default function Layout({ children }: { children: React.ReactNode }) {
  const [open, setOpen] = useState(false)
  const location = useLocation()

  const currentPage = NAV.find((n) => n.to === location.pathname)?.label ?? 'CrawlerAI'

  return (
    <div className={styles.root}>
      {/* Mobile overlay */}
      {open && <div className={styles.overlay} onClick={() => setOpen(false)} />}

      {/* Sidebar */}
      <aside className={`${styles.sidebar} ${open ? styles.open : ''}`}>
        <div className={styles.brand}>
          <span className={styles.logo}>◈</span>
          <span className={styles.brandName}>CrawlerAI</span>
        </div>

        <nav className={styles.nav}>
          {NAV.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === '/'}
              className={({ isActive }) =>
                `${styles.navItem} ${isActive ? styles.active : ''}`
              }
              onClick={() => setOpen(false)}
            >
              <span className={styles.navIcon}>{item.icon}</span>
              <span className={styles.navLabel}>{item.label}</span>
            </NavLink>
          ))}
        </nav>

        <div className={styles.sidebarFooter}>
          <a href="http://localhost:8070/docs" target="_blank" rel="noreferrer" className={styles.docsLink}>
            <span>API Docs</span>
            <span className={styles.ext}>↗</span>
          </a>
        </div>
      </aside>

      {/* Main */}
      <div className={styles.main}>
        <header className={styles.header}>
          <button className={styles.menuBtn} onClick={() => setOpen(!open)} aria-label="Menu">
            <span /><span /><span />
          </button>
          <h1 className={styles.pageTitle}>{currentPage}</h1>
        </header>

        <main className={styles.content}>
          {children}
        </main>
      </div>
    </div>
  )
}
