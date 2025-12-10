import { useEffect, useMemo, useState } from 'react'

export default function ImageViewer({ selectedTitle, imageB64, onGenerate, generating, selectedRecipe, videoMode, setVideoMode, onGenerateVideo }) {
  const [prompt, setPrompt] = useState(selectedTitle ? `${selectedTitle}, plated, studio lighting` : '')
  useEffect(()=>{ if (selectedTitle) setPrompt(`${selectedTitle}, plated, studio lighting`) }, [selectedTitle])
  const styles = useMemo(()=>[
    'plated, studio lighting',
    'rustic wooden table, natural light',
    'macro food photography, shallow depth of field',
    'fine dining plating, cinematic lighting',
  ], [])
  return (
    <section className="panel">
      <h2 className="panel-title">Image</h2>
      <div className="split">
        <div className="col">
          <div className="row">
            <input className="input" value={prompt} onChange={e=>setPrompt(e.target.value)} placeholder="Dish name, style, lighting"  />
            <button className="btn primary" onClick={()=>onGenerate(prompt)} disabled={!prompt.trim() || generating}>{generating ? 'Generating...' : 'Generate Image'}</button>
          </div>
          {/* <div className="chips">
            {styles.map((s,i)=>(
              <button key={i} className="pill" onClick={()=>setPrompt(`${selectedTitle || 'Dish'}, ${s}`)}>{s}</button>
            ))}
          </div> */}
          {selectedRecipe && (
            <div className="panel-sub">
              {selectedRecipe.title}
            </div>
          )}
          <div className="row">
            <select className="select" value={videoMode} onChange={e=>setVideoMode(e.target.value)}>
              <option value="single">Single Cover</option>
              <option value="storyboard">Storyboard (per step)</option>
            </select>
            <button className="btn" onClick={onGenerateVideo} disabled={!selectedRecipe}>Generate Video</button>
          </div>
        </div>
        <div className="col">
          <div className="image-wrap">
            {generating ? (
              <div className="loading-container">
                <div className="spinner"></div>
                <p>Generating image...</p>
              </div>
            ) : imageB64 ? (
              <img src={`data:image/jpeg;base64,${imageB64}`} alt="Food" />
            ) : (
              <div className="empty">No image yet.</div>
            )}
          </div>
        </div>
      </div>
    </section>
  )
}
