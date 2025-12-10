import { useMemo } from 'react'

export default function IngredientForm({ ingredientsText, setIngredientsText, preferences, setPreferences, parsedIngredients, onGenerate, loading }) {
  const chips = useMemo(() => parsedIngredients, [parsedIngredients])
  return (
    <section className="panel">
      <h2 className="panel-title">Ingredients</h2>
      <p className="panel-sub">Type ingredients separated by commas or edit chips below.</p>
      <div className="row">
        <input className="input" value={ingredientsText} onChange={e => setIngredientsText(e.target.value)} placeholder="tomato, basil, garlic" />
        <button className="btn primary" onClick={onGenerate} disabled={loading}>{loading ? 'Generating...' : 'Generate Recipes'}</button>
      </div>
      <div className="chips">
        {chips.map((c, i) => (
          <span key={i} className="chip">{c}</span>
        ))}
        {chips.length === 0 && <span className="muted">No ingredients yet</span>}
      </div>
      <div className="prefs">
        <label><input type="checkbox" checked={preferences.vegetarian} onChange={e => setPreferences({ ...preferences, vegetarian: e.target.checked })} /> Vegetarian</label>
        <label><input type="checkbox" checked={preferences.vegan} onChange={e => setPreferences({ ...preferences, vegan: e.target.checked })} /> Vegan</label>
        <label><input type="checkbox" checked={preferences.low_carb} onChange={e => setPreferences({ ...preferences, low_carb: e.target.checked })} /> Low‑carb</label>
      </div>
    </section>
  )
}
