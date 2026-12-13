import { HashRouter, Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import Approvals from './pages/Approvals'
import Clients from './pages/Clients'
import Evals from './pages/Evals'
import { Integrations, Placeholder } from './pages/Misc'
import Overview from './pages/Overview'
import Traces from './pages/Traces'

export default function App() {
  return (
    <HashRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<Overview />} />
          <Route path="approvals" element={<Approvals />} />
          <Route path="traces" element={<Traces />} />
          <Route path="evals" element={<Evals />} />
          <Route path="reports" element={<Placeholder title="Reports" note="Phase 2: weekly client reports generated from traces and evals, exported to PDF." />} />
          <Route path="clients" element={<Clients />} />
          <Route path="billing" element={<Clients billing />} />
          <Route path="integrations" element={<Integrations />} />
          <Route path="settings" element={<Placeholder title="Settings" note="Phase 2: routing policies, approval thresholds and API keys for each tenant." />} />
        </Route>
      </Routes>
    </HashRouter>
  )
}
