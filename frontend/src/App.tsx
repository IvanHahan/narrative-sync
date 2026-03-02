import { BrowserRouter, Route, Routes } from 'react-router-dom'
import UploadPage from './pages/Upload'
import ProjectPage from './pages/Project'

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<UploadPage />} />
        <Route path="/projects/:id" element={<ProjectPage />} />
      </Routes>
    </BrowserRouter>
  )
}
