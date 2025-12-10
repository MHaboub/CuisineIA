import { useState } from 'react'
import './App.css'
import IngredientForm from './components/IngredientForm'
import RecipeList from './components/RecipeList'
import ImageViewer from './components/ImageViewer'
import VideoPlayer from './components/VideoPlayer'

const API = 'http://127.0.0.1:8000/api'

function App() {
  const [activeTab, setActiveTab] = useState('ingredients')
  const [ingredientsText, setIngredientsText] = useState('tomato, basil, garlic')
  const [preferences, setPreferences] = useState({ vegetarian: true, vegan: false, low_carb: false })
  const [recipes, setRecipes] = useState([])
  const [selectedRecipeIndex, setSelectedRecipeIndex] = useState(null)
  const [loading, setLoading] = useState(false)
  const [imageB64, setImageB64] = useState('')
  const [videoPath, setVideoPath] = useState('')
  const [videoMode, setVideoMode] = useState('storyboard')
  const [imageLoading, setImageLoading] = useState(false)
  const [videoLoading, setVideoLoading] = useState(false)

  const parsedIngredients = ingredientsText.split(',').map(s => s.trim()).filter(Boolean)
  const selectedRecipe = selectedRecipeIndex != null ? recipes[selectedRecipeIndex] : null

  const generateRecipes = async () => {
    setLoading(true)
    setRecipes([])
    setImageB64('')
    setVideoPath('')
    setSelectedRecipeIndex(null)
    const body = { ingredients: parsedIngredients, preferences }
    console.log("Request body:", body)
    const res = await fetch(`${API}/recipes/generate`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
    const data = await res.json()
    setRecipes(data)
    setActiveTab('recipes')
    setLoading(false)
  }

  const generateImage = async (prompt) => {
    setImageB64('')
    setImageLoading(true)
    const res = await fetch(`${API}/images/generate`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ prompt }) })
    const data = await res.json()
    setImageB64(data.image_base64)
    setActiveTab('image')
    setImageLoading(false)
  }

  const generateVideo = async () => {
    const recipe = selectedRecipe || (recipes.length > 0 ? recipes[0] : null)
    if (!recipe) return
    if (!selectedRecipe) setSelectedRecipeIndex(0)
    setVideoPath('')
    setVideoLoading(true)
    const res = await fetch(`${API}/videos/generate`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ recipe, voice: 'en', mode: videoMode }) })
    const data = await res.json()
    setVideoPath(data.video_path)
    setActiveTab('video')
    setVideoLoading(false)
  }

  return (
    <div className="app-root">
      <header className="app-header">
        <div className="brand">
          <img src="/logo.svg" alt="CuisinierIA Logo" className="logo" />
          CuisinierIA
        </div>
        <nav className="tabs">
          {['ingredients','recipes','image','video'].map(t => (
            <button key={t} className={`tab ${activeTab===t?'active':''}`} onClick={() => setActiveTab(t)}>{t.charAt(0).toUpperCase()+t.slice(1)}</button>
          ))}
        </nav>
      </header>

      <main className="app-main">
        {activeTab === 'ingredients' && (
          <IngredientForm
            ingredientsText={ingredientsText}
            setIngredientsText={setIngredientsText}
            preferences={preferences}
            setPreferences={setPreferences}
            parsedIngredients={parsedIngredients}
            onGenerate={generateRecipes}
            loading={loading}
          />
        )}

        {activeTab === 'recipes' && (
          <RecipeList
            recipes={recipes}
            selectedIndex={selectedRecipeIndex}
            onSelect={setSelectedRecipeIndex}
            onGenerateImage={title => generateImage(`${title}, plated, studio lighting`)}
            onGoImage={() => setActiveTab('image')}
            onGoVideo={() => setActiveTab('video')}
          />
        )}

        {activeTab === 'image' && (
          <ImageViewer
            selectedTitle={selectedRecipe?.title || ''}
            imageB64={imageB64}
            onGenerate={generateImage}
            generating={imageLoading}
            selectedRecipe={selectedRecipe}
            videoMode={videoMode}
            setVideoMode={setVideoMode}
            onGenerateVideo={generateVideo}
          />
        )}

        {activeTab === 'video' && (
          <VideoPlayer
            selectedRecipe={selectedRecipe}
            videoPath={videoPath}
            videoMode={videoMode}
            setVideoMode={setVideoMode}
            onGenerate={generateVideo}
            generating={videoLoading}
          />
        )}
      </main>
    </div>
  )
}

export default App
