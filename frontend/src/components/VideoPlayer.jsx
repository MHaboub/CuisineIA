export default function VideoPlayer({ selectedRecipe, videoPath, videoMode, setVideoMode, onGenerate, generating }) {
  return (
    <section className="panel">
      <h2 className="panel-title">Video</h2>
      <div className="row">
        <select className="select" value={videoMode} onChange={e=>setVideoMode(e.target.value)}>
          <option value="single">Single Cover</option>
          <option value="storyboard">Storyboard (per step)</option>
        </select>
        <button className="btn primary" onClick={onGenerate} disabled={!selectedRecipe || generating}>{generating ? 'Generating...' : 'Generate Video'}</button>
      </div>
      <div className="video-wrap">
        {videoPath ? (
          <video src={videoPath} controls />
        ) : (
          <div className="empty">No video yet.</div>
        )}
      </div>
      {!selectedRecipe && <div className="muted">Select a recipe in the Recipes tab.</div>}
    </section>
  )
}
