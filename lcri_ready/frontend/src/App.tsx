import { HashRouter, Navigate, Route, Routes } from 'react-router-dom'
import { Home } from './pages/Home'
import { Boundary } from './Boundary'
import { About } from './pages/About'
import { Layout } from './Layout'
import { LookupPage } from './pages/LookupPage'
import { Missing } from './pages/Missing'
import { Playground } from './pages/Playground'
import { Privacy, Terms } from './pages/Legal'
import { SystemPage } from './pages/SystemPage'
import { UploadPage } from './pages/UploadPage'
import { useData } from './data'

// Hash routing keeps the static server simple: no rewrite rules are needed.
export function App() {
  const data = useData()
  return (
    <HashRouter>
      <Boundary>
      <Routes>
        <Route element={<Layout data={data} />}>
          <Route index element={<Home />} />
          <Route path="lookup" element={<LookupPage />} />
          <Route path="system" element={<SystemPage />} />
          <Route path="about" element={<About />} />
          <Route path="playground" element={<Playground />} />
          <Route path="terms" element={<Terms />} />
          <Route path="privacy" element={<Privacy />} />
          <Route path="upload" element={<UploadPage />} />
          <Route path="map" element={<Navigate to="/" replace />} />
          <Route path="timeline" element={<Navigate to="/about" replace />} />
          <Route path="how-it-works" element={<Navigate to="/about" replace />} />
          <Route path="*" element={<Missing />} />
        </Route>
      </Routes>
      </Boundary>
    </HashRouter>
  )
}
