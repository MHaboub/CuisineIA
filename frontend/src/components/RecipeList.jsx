export default function RecipeList({ recipes, selectedIndex, onSelect, onGenerateImage, onGoImage, onGoVideo }) {
  return (
    <section className="panel">
      <h2 className="panel-title">Recipes</h2>
      {recipes.length === 0 && <div className="empty">No recipes yet. Generate from Ingredients.</div>}
      <div className="grid">
        {recipes.map((r, idx) => (
          <div key={idx} className={`card ${selectedIndex===idx?'selected':''}`} onClick={() => onSelect(idx)}>
            <div className="card-header">
              <h3 className="card-title">{r.title}</h3>
              <div className="meta">
                {r.servings && <span>Servings {r.servings}</span>}
                {r.difficulty && <span>{r.difficulty}</span>}
                {r.total_time_min && <span>{r.total_time_min}m</span>}
              </div>
            </div>
            <div className="card-body">
              {r.summary && <div className="block"><strong>Summary:</strong> {r.summary}</div>}
              <div className="block"><strong>Ingredients:</strong> {r.ingredients.join(', ')}</div>
              {r.equipment && r.equipment.length > 0 && (
                <div className="block"><strong>Equipment:</strong> {r.equipment.join(', ')}</div>
              )}
              {r.nutrition && (
                <div className="block"><strong>Nutrition:</strong> Calories {Math.round(r.nutrition.calories)}kcal, Protein {r.nutrition.protein}g, Carbs {r.nutrition.carbs}g, Fat {r.nutrition.fat}g</div>
              )}
              {r.chef_tips && r.chef_tips.length>0 && (
                <div className="block"><strong>Chef Tips:</strong> {r.chef_tips.join(' • ')}</div>
              )}
              {r.substitutions && r.substitutions.length>0 && (
                <div className="block"><strong>Substitutions:</strong> {r.substitutions.join(' • ')}</div>
              )}
              {r.allergens && r.allergens.length>0 && (
                <div className="block"><strong>Allergens:</strong> {r.allergens.join(', ')}</div>
              )}
              {(r.plating || r.wine_pairing || r.cuisine) && (
                <div className="block"><strong>Extras:</strong> {[r.plating, r.wine_pairing, r.cuisine].filter(Boolean).join(' | ')}</div>
              )}
              <ol className="steps">
                {r.steps.map((s, i) => (
                  <li key={i}>
                    <div>{s.text}</div>
                    <div className="step-meta">
                      {typeof s.duration_sec === 'number' && <span>{Math.round(s.duration_sec/60)}m</span>}
                      {typeof s.temperature_c === 'number' && <span>{s.temperature_c}°C</span>}
                      {s.tools && s.tools.length>0 && <span>{s.tools.join(', ')}</span>}
                      {s.action && <span>{s.action}</span>}
                      {s.target_texture && <span>{s.target_texture}</span>}
                      {s.safety && <span>{s.safety}</span>}
                      {s.tip && <span>{s.tip}</span>}
                      {typeof s.wait_time_sec === 'number' && <span>rest {Math.round(s.wait_time_sec/60)}m</span>}
                    </div>
                  </li>
                ))}
              </ol>
            </div>
            <div className="card-actions">
              <button className="btn" onClick={(e)=>{e.stopPropagation(); onSelect(idx); onGenerateImage(r.title); onGoImage();}}>Image</button>
              <button className="btn" onClick={(e)=>{e.stopPropagation(); onSelect(idx); onGoVideo();}}>Video</button>
            </div>
          </div>
        ))}
      </div>
    </section>
  )}
