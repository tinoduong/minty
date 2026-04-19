import { useState, useEffect } from 'react'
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

export default function App() {
  const [tab, setTab] = useState(tabFromHash)

  useEffect(() => {
    if (!window.location.hash) {
      history.replaceState(null, '', '#dashboard')
    }
    const onHashChange = () => setTab(tabFromHash())
    window.addEventListener('hashchange', onHashChange)
    return () => window.removeEventListener('hashchange', onHashChange)
  }, [])

  const handleNav = (newTab) => {
    history.pushState(null, '', '#' + newTab.toLowerCase())
    setTab(newTab)
  }

  return (
    <>
      <header className="app-header">
        <div className="header-inner">
          <span className="app-title">Finance</span>
          <Nav active={tab} onNav={handleNav} />
        </div>
      </header>
      <div className="page-content">
        {tab === 'Dashboard'    && <Dashboard />}
        {tab === 'Transactions' && <Transactions />}
        {tab === 'Insights'     && <Insights />}
        {tab === 'Upload'       && <Upload />}
        {tab === 'Settings'     && <Settings />}
      </div>
    </>
  )
}
