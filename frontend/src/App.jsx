import { useState, useEffect } from 'react'
import { PrivacyContext } from './PrivacyContext'
import Nav from './components/Nav'
import Dashboard from './pages/Dashboard'
import Transactions from './pages/Transactions'
import Insights from './pages/Insights'
import Upload from './pages/Upload'
import Settings from './pages/Settings'

const TABS = ['Dashboard', 'Transactions', 'Insights', 'Upload', 'Settings']

function tabFromHash() {
  const slug = window.location.hash.slice(1).split('?')[0].toLowerCase()
  return TABS.find(t => t.toLowerCase() === slug) || 'Dashboard'
}

function EyeIcon({ open }) {
  return open ? (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/>
      <circle cx="12" cy="12" r="3"/>
    </svg>
  ) : (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94"/>
      <path d="M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19"/>
      <line x1="1" y1="1" x2="23" y2="23"/>
    </svg>
  )
}

export default function App() {
  const [tab, setTab] = useState(tabFromHash)
  const [privacy, setPrivacy] = useState(false)

  useEffect(() => {
    if (!window.location.hash) {
      history.replaceState(null, '', '#dashboard')
    }
    const onHashChange = () => setTab(tabFromHash())
    window.addEventListener('hashchange', onHashChange)
    return () => window.removeEventListener('hashchange', onHashChange)
  }, [])

  useEffect(() => {
    document.body.classList.toggle('privacy', privacy)
  }, [privacy])

  const handleNav = (newTab) => {
    history.pushState(null, '', '#' + newTab.toLowerCase())
    setTab(newTab)
  }

  return (
    <PrivacyContext.Provider value={privacy}>
      <header className="app-header">
        <div className="header-inner">
          <div className="app-logo">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M12 3C9 3 5 6.5 5 11c0 3.5 1.8 6.5 4.5 8.2C10.5 20 11 20.5 11 21h2c0-.5.5-1 1.5-1.8C17.2 17.5 19 14.5 19 11c0-4.5-4-8-7-8z" fill="#1d9e75"/>
              <path d="M12 3c0 0 2 4 2 8s-2 8-2 8" stroke="#0f6e56" strokeWidth="1" strokeLinecap="round"/>
              <path d="M8 9c2-1 4-1 6 0" stroke="#0f6e56" strokeWidth="1" strokeLinecap="round"/>
              <path d="M7.5 13c2-1 5-1 7 0" stroke="#0f6e56" strokeWidth="1" strokeLinecap="round"/>
            </svg>
            <span className="app-title">MINT<span className="app-title-y">y</span></span>
          </div>
          <Nav active={tab} onNav={handleNav} />
          <button
            className={`privacy-toggle${privacy ? ' active' : ''}`}
            onClick={() => setPrivacy(p => !p)}
            title={privacy ? 'Show numbers' : 'Hide numbers'}
          >
            <EyeIcon open={!privacy} />
            Blur
          </button>
        </div>
      </header>
      <div className="page-content">
        {tab === 'Dashboard'    && <Dashboard />}
        {tab === 'Transactions' && <Transactions />}
        {tab === 'Insights'     && <Insights />}
        {tab === 'Upload'       && <Upload />}
        {tab === 'Settings'     && <Settings />}
      </div>
    </PrivacyContext.Provider>
  )
}
