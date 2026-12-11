import { HashRouter, Route, Routes } from 'react-router-dom'
import { About } from './pages/About'
import { How } from './pages/How'
import { Layout } from './Layout'
import { LookupPage } from './pages/LookupPage'
import { Missing } from './pages/Missing'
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
      <Routes>
        <Route element={<Layout data={data} />}>
          <Route index element={<Story />} />
          <Route path="lookup" element={<LookupPage />} />
          <Route path="system" element={<SystemPage />} />
          <Route path="timeline" element={<TimelinePage />} />
          <Route path="how-it-works" element={<How />} />
          <Route path="about" element={<About />} />
          <Route path="upload" element={<UploadPage />} />
          <Route path="*" element={<Missing />} />
        </Route>
      </Routes>
    </HashRouter>
  )
}
