import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './styles/global.css'
import App from './App'

const racine = document.getElementById('root')
if (!racine){
  throw new Error ("La div #root est introuvable dans index.html")
}
createRoot(racine).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
