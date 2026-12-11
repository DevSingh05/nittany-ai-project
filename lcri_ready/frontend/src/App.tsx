import { HashRouter, Route, Routes } from 'react-router-dom'
import { Boundary } from './Boundary'
import { About } from './pages/About'
import { How } from './pages/How'
import { Layout } from './Layout'
import { LookupPage } from './pages/LookupPage'
import { Missing } from './pages/Missing'
import { MapPage } from './pages/MapPage'
import { Playground } from './pages/Playground'
import { Privacy, Terms } from './pages/Legal'
import { Story } from './pages/Story'
import { SystemPage } from './pages/SystemPage'
import { TimelinePage } from './pages/TimelinePage'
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
          <Route index element={<Story />} />
          <Route path="lookup" element={<LookupPage />} />
          <Route path="system" element={<SystemPage />} />
          <Route path="timeline" element={<TimelinePage />} />
          <Route path="how-it-works" element={<How />} />
          <Route path="about" element={<About />} />
          <Route path="map" element={<MapPage />} />
          <Route path="playground" element={<Playground />} />
          <Route path="terms" element={<Terms />} />
          <Route path="privacy" element={<Privacy />} />
          <Route path="upload" element={<UploadPage />} />
          <Route path="*" element={<Missing />} />
        </Route>
      </Routes>
      </Boundary>
    </HashRouter>
  )
}
