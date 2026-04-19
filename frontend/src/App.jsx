import { useState } from 'react'
import Nav from './components/Nav'
import Dashboard from './pages/Dashboard'
import Transactions from './pages/Transactions'
import Insights from './pages/Insights'
import Upload from './pages/Upload'
import Settings from './pages/Settings'

export default function App() {
  const [tab, setTab] = useState('Dashboard')

  return (
    <>
      <header className="app-header">
        <div className="header-inner">
          <span className="app-title">Finance</span>
          <Nav active={tab} onNav={setTab} />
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
