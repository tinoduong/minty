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
      <Nav active={tab} onNav={setTab} />
      {tab === 'Dashboard'    && <Dashboard />}
      {tab === 'Transactions' && <Transactions />}
      {tab === 'Insights'     && <Insights />}
      {tab === 'Upload'       && <Upload />}
      {tab === 'Settings'     && <Settings />}
    </>
  )
}
