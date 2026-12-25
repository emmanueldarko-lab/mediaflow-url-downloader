import { useEffect, useState } from 'react'
import { ArrowRight, CheckCircle2, Clock3, Download, FileAudio, FileVideo, Film, History, Info, Link2, Loader2, LockKeyhole, LogIn, LogOut, Menu, ShieldCheck, UploadCloud, UserPlus, X } from 'lucide-react'
import { api } from './api'

type User = { id: string; email: string; username: string; role: string }
type FormatOption = { id: string; label: string; kind: 'video' | 'audio'; ext: string }
type VideoInfo = {
  available: boolean; platform?: string; title?: string; thumbnail?: string; creator?: string;
  duration?: number; view_count?: number; formats?: FormatOption[]; message?: string; reason?: string
}

function formatDuration(seconds?: number): string {
  if (!seconds || seconds < 0) return ''
  const h = Math.floor(seconds / 3600), m = Math.floor((seconds % 3600) / 60), s = Math.floor(seconds % 60)
  return h ? `${h}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}` : `${m}:${String(s).padStart(2, '0')}`
}

export default function App() {
  const [user, setUser] = useState<User | null>(null)
  const [url, setUrl] = useState('')
  const [videoInfo, setVideoInfo] = useState<VideoInfo | null>(null)
  const [formatId, setFormatId] = useState('best')
  const [busy, setBusy] = useState(false)
  const [downloading, setDownloading] = useState(false)
  const [error, setError] = useState('')
  const [history, setHistory] = useState<any[]>([])
  const [file, setFile] = useState<File | null>(null)
  const [format, setFormat] = useState('mp4')
  const [operation, setOperation] = useState('convert')
  const [authMode, setAuthMode] = useState<'login'|'register'|null>(null)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [username, setUsername] = useState('')
  const [showHistory, setShowHistory] = useState(false)
  const [mobileMenu, setMobileMenu] = useState(false)
  const [notice, setNotice] = useState('')

  useEffect(() => {
    const token = localStorage.getItem('access_token')
    if (token) api.get('/auth/me').then(r => setUser(r.data)).catch(() => localStorage.removeItem('access_token'))
  }, [])
  async function loadHistory() {
    if (!user) return
    try { const r = await api.get('/processing/jobs'); setHistory(r.data.items || []) } catch { setError('Could not load your processing history.') }
  }
  useEffect(() => { loadHistory() }, [user])

  function resetUrlResult() { setVideoInfo(null); setFormatId('best'); setNotice(''); setError('') }

  async function fetchVideoInfo() {
    resetUrlResult()
    if (!url.trim()) { setError('Paste a YouTube or Facebook video URL first.'); return }
    setBusy(true)
    try {
      const r = await api.post('/videos/metadata', { url })
      setVideoInfo(r.data)
      setFormatId(r.data.formats?.[0]?.id || 'best')
      setNotice(`${r.data.platform?.toUpperCase() || 'Video'} found: ${r.data.title || 'Ready to download'}`)
    } catch (e: any) {
      setError(e.response?.data?.detail || 'Unable to read this video URL. Check the link and try again.')
    } finally { setBusy(false) }
  }

  async function downloadFromUrl() {
    if (!videoInfo?.available) return
    setError(''); setNotice('')
    setDownloading(true)
    try {
      const r = await api.post('/videos/download', { url, format_id: formatId }, { responseType: 'blob' })
      const disposition = String(r.headers['content-disposition'] || '')
      const match = disposition.match(/filename="?([^";]+)"?/i)
      const ext = formatId === 'audio_mp3' ? 'mp3' : 'mp4'
      const filename = match?.[1] || `${(videoInfo.title || 'video').replace(/[^A-Za-z0-9._-]+/g, '_')}.${ext}`
      const objectUrl = URL.createObjectURL(r.data)
      const anchor = document.createElement('a')
      anchor.href = objectUrl
      anchor.download = filename
      document.body.appendChild(anchor); anchor.click(); anchor.remove()
      URL.revokeObjectURL(objectUrl)
      setNotice('Your download has started.')
    } catch (e: any) {
      let message = 'Could not download this video.'
      const data = e.response?.data
      if (data instanceof Blob) {
        try { message = (JSON.parse(await data.text()).detail) || message } catch { /* keep default */ }
      } else if (data?.detail) { message = data.detail }
      setError(message)
    } finally { setDownloading(false) }
  }

  async function authenticate(e: React.FormEvent) {
    e.preventDefault(); setError(''); setBusy(true)
    try {
      const endpoint = authMode === 'register' ? '/auth/register' : '/auth/login'
      const payload = authMode === 'register' ? { email, password, username } : { email, password }
      const r = await api.post(endpoint, payload)
      localStorage.setItem('access_token', r.data.access_token)
      setUser(r.data.user); setAuthMode(null); setPassword(''); setNotice('You are signed in.')
    } catch (e: any) { setError(e.response?.data?.detail || 'Authentication failed.') }
    finally { setBusy(false) }
  }
  async function submitUpload(e: React.FormEvent) {
    e.preventDefault(); setError(''); setNotice('')
    if (!user) { setAuthMode('login'); return }
    if (!file) { setError('Choose a media file you own or are authorized to process.'); return }
    const body = new FormData(); body.append('file', file); body.append('output_format', format); body.append('operation', operation)
    setBusy(true)
    try {
      const r = await api.post('/processing/jobs', body, { headers: { 'Content-Type': 'multipart/form-data' } })
      setNotice(`Job ${r.data.id} queued successfully.`); setFile(null); await loadHistory()
    } catch (e: any) { setError(e.response?.data?.detail || 'Could not create processing job.') }
    finally { setBusy(false) }
  }
  async function downloadJob(id: string) {
    try {
      await api.get(`/downloads/jobs/${id}`)
      const response = await api.get(`/downloads/file/${id}`, { responseType: 'blob' })
      const objectUrl = URL.createObjectURL(response.data)
      const anchor = document.createElement('a')
      anchor.href = objectUrl
      anchor.download = `processed-${id}.${history.find(j => j.id === id)?.output_format || 'media'}`
      document.body.appendChild(anchor); anchor.click(); anchor.remove()
      URL.revokeObjectURL(objectUrl)
    } catch (e: any) { setError(e.response?.data?.detail || 'This file is not ready or is unavailable.') }
  }
  function signOut() { localStorage.removeItem('access_token'); setUser(null); setHistory([]); setNotice('Signed out.') }
  const nav = <><button onClick={() => {setShowHistory(false);setMobileMenu(false)}}>Home</button><button onClick={() => {setShowHistory(true);setMobileMenu(false)}}>Processing History</button><a href="#about" onClick={() => setMobileMenu(false)}>About</a></>
  return <div className="app-shell">
    <header className="topbar"><div className="nav-inner">
      <a className="brand" href="#"><span className="brand-mark"><Film size={21}/></span><span>Media<span className="brand-blue">Flow</span><small>URL VIDEO DOWNLOADER</small></span></a>
      <nav className="desktop-nav">{nav}</nav>
      <div className="nav-actions">{user ? <><span className="user-chip">{user.username || user.email}</span><button className="outline-btn" onClick={signOut}><LogOut size={16}/> Sign out</button></> : <><button className="text-btn" onClick={() => setAuthMode('login')}>Sign in</button><button className="primary-btn small" onClick={() => setAuthMode('register')}>Create account</button></>}
      <button className="menu-btn" onClick={() => setMobileMenu(!mobileMenu)}>{mobileMenu ? <X/> : <Menu/>}</button></div>
    </div>{mobileMenu && <div className="mobile-nav">{nav}</div>}</header>

    <main>
      {showHistory ? <section className="history-page">
        <div className="section-heading"><div><span className="eyebrow">YOUR WORKSPACE</span><h1>Processing history</h1><p>Review jobs created from your authorized media uploads.</p></div><button className="outline-btn" onClick={loadHistory}><History size={16}/> Refresh</button></div>
        {!user ? <div className="empty-state"><LockKeyhole/><h3>Sign in to view your history</h3><button className="primary-btn" onClick={() => setAuthMode('login')}>Sign in</button></div> :
          history.length === 0 ? <div className="empty-state"><History/><h3>No processing jobs yet</h3><p>Your jobs will appear here after you upload media.</p><button className="primary-btn" onClick={() => setShowHistory(false)}>Start processing</button></div> :
          <div className="table-wrap"><table><thead><tr><th>File</th><th>Operation</th><th>Format</th><th>Status</th><th>Created</th><th></th></tr></thead><tbody>{history.map(j=><tr key={j.id}><td><div className="file-cell"><FileVideo size={18}/><span>{j.original_filename}</span></div></td><td>{j.operation}</td><td>{j.output_format?.toUpperCase()}</td><td><span className={`status ${j.status.toLowerCase()}`}>{j.status}</span></td><td>{new Date(j.created_at).toLocaleString()}</td><td>{j.status==='COMPLETED' && <button className="icon-btn" onClick={()=>downloadJob(j.id)} title="Download"><Download size={17}/></button>}</td></tr>)}</tbody></table></div>}
      </section> : <>
        <section className="hero">
          <div className="hero-copy"><span className="eyebrow"><span className="pulse"></span> URL-ONLY VIDEO DOWNLOADER</span><h1>Paste a link.<br/><span>Save the video.</span></h1><p>Download YouTube and Facebook videos or audio using just the URL. Pick a quality and save it straight to your device.</p>
            <div className="trust-row"><span><ShieldCheck size={16}/> Authorized &amp; public media</span><span><LockKeyhole size={16}/> No account required</span></div>
          </div>
          <div className="hero-art"><div className="art-orbit orbit-one"></div><div className="art-orbit orbit-two"></div><div className="art-card"><div className="art-icon"><FileVideo size={30}/></div><div className="art-lines"><i></i><i></i><i></i></div><div className="art-check"><CheckCircle2 size={22}/></div></div><div className="float-pill"><CheckCircle2 size={15}/> Ready to download</div></div>
        </section>

        <section className="workspace">
          <div className="section-heading"><div><span className="eyebrow">GET STARTED</span><h2>Download by URL</h2><p>Paste a YouTube or Facebook link, choose a quality, and download.</p></div><span className="secure-label"><ShieldCheck size={15}/> HTTPS links only</span></div>
          <div className="workspace-grid">
            <div className="panel url-panel"><div className="panel-title"><span className="panel-icon"><Link2 size={19}/></span><div><h3>Download from a URL</h3><p>YouTube &amp; Facebook, no sign-in needed</p></div></div>
              <label className="field-label" htmlFor="url">Video URL</label><div className="url-input"><input id="url" value={url} onChange={e=>{setUrl(e.target.value);resetUrlResult()}} placeholder="Paste a YouTube or Facebook URL..." onKeyDown={e=>e.key==='Enter'&&!videoInfo&&fetchVideoInfo()}/><button title="Paste from clipboard" onClick={async()=>{try{setUrl(await navigator.clipboard.readText());resetUrlResult()}catch{setError('Clipboard access was not granted.')}}}>Paste</button>{url && <button className="clear-btn" onClick={()=>{setUrl('');resetUrlResult()}}><X size={15}/></button>}</div>
              <button className="primary-btn full" onClick={fetchVideoInfo} disabled={busy || downloading}>{busy?<Loader2 className="spin"/>:<ArrowRight size={17}/>} Fetch video info</button>
              {videoInfo?.available ? <div style={{marginTop:16,border:'1px solid #e2e8f0',borderRadius:12,padding:12,background:'#f8fafc'}}>
                <div style={{display:'flex',gap:12,alignItems:'center'}}>
                  {videoInfo.thumbnail && <img src={videoInfo.thumbnail} alt="Video thumbnail" style={{width:96,height:54,objectFit:'cover',borderRadius:7,flexShrink:0}}/>}
                  <div style={{minWidth:0}}>
                    <strong style={{display:'block',fontSize:12,color:'#0f172a',overflow:'hidden',textOverflow:'ellipsis',whiteSpace:'nowrap'}}>{videoInfo.title}</strong>
                    <span style={{display:'block',fontSize:11,color:'#64748b',marginTop:4}}>
                      {videoInfo.platform?.toUpperCase()}
                      {videoInfo.creator ? ` · ${videoInfo.creator}` : ''}
                      {videoInfo.duration ? ` · ${formatDuration(videoInfo.duration)}` : ''}
                    </span>
                  </div>
                </div>
                <div className="form-row" style={{margin:'12px 0 0',gridTemplateColumns:'1fr'}}>
                  <div><label className="field-label" htmlFor="quality">Quality / format</label>
                    <select id="quality" value={formatId} onChange={e=>setFormatId(e.target.value)} style={{width:'100%',height:40,borderRadius:8,border:'1px solid #cbd5e1',padding:'0 10px',background:'#fff'}}>
                      {(videoInfo.formats || [{id:'best',label:'Best quality (MP4)',kind:'video',ext:'mp4'}]).map(f=><option key={f.id} value={f.id}>{f.label}</option>)}
                    </select>
                  </div>
                </div>
                <button className="primary-btn full" style={{marginTop:12}} onClick={downloadFromUrl} disabled={downloading || busy}>{downloading?<Loader2 className="spin"/>:<Download size={17}/>} {downloading?'Preparing your download...':'Download now'}</button>
              </div> : videoInfo && <div className="result-box error-box"><Info size={18}/><div><strong>Video unavailable</strong><p>{videoInfo.reason || 'Could not read this link.'}</p></div></div>}
              <div className="platforms"><span>Recognized platforms</span><div><b className="yt">▶ YouTube</b><b className="fb">f Facebook</b></div></div>
              <p className="microcopy"><Info size={13}/> Only download content you own or have permission to download.</p>
            </div>
            <div className="panel upload-panel"><div className="panel-title"><span className="panel-icon"><UploadCloud size={19}/></span><div><h3>Convert your own media</h3><p>Optional: convert a file or extract its audio</p></div></div>
              <form onSubmit={submitUpload}><label className="dropzone"><input type="file" accept="video/mp4,video/webm,video/quicktime,audio/mpeg,audio/wav,audio/mp4,.mp4,.webm,.mov,.mp3,.wav,.m4a" onChange={e=>setFile(e.target.files?.[0]||null)}/><UploadCloud size={25}/><strong>{file ? file.name : 'Choose a media file'}</strong><span>{file ? `${(file.size/1024/1024).toFixed(1)} MB selected` : 'MP4, WebM, MOV, MP3, WAV, M4A'}</span></label>
                <div className="form-row"><div><label className="field-label">Action</label><select value={operation} onChange={e=>setOperation(e.target.value)}><option value="convert">Convert format</option><option value="extract_audio">Extract audio</option></select></div><div><label className="field-label">Output format</label><select value={format} onChange={e=>setFormat(e.target.value)}>{(operation==='extract_audio'?['mp3','wav','m4a']:['mp4','webm','mov']).map(f=><option key={f}>{f}</option>)}</select></div></div>
                <button className="primary-btn full" type="submit" disabled={busy || downloading}>{busy?<Loader2 className="spin"/>:<FileAudio size={17}/>} {user?'Start processing':'Sign in to process'}</button></form>
                <p className="microcopy"><Info size={13}/> Only upload content you own or have permission to process.</p>
            </div>
          </div>
          {(error||notice) && <div className={`alert ${error?'alert-error':'alert-success'}`}>{error||notice}<button onClick={()=>{setError('');setNotice('')}}><X size={15}/></button></div>}
        </section>
        <section className="steps" id="about"><div className="section-heading centered"><span className="eyebrow">HOW IT WORKS</span><h2>Three steps to your video</h2><p>Just a link. No complicated setup.</p></div><div className="step-grid"><div><span>01</span><Link2/><h3>Paste URL</h3><p>Drop in a public YouTube or Facebook video link.</p></div><div><span>02</span><Clock3/><h3>Choose quality</h3><p>Preview the video and pick MP4 quality or MP3 audio.</p></div><div><span>03</span><Download/><h3>Download</h3><p>Save the file directly to your device.</p></div></div></section>
      </>}
    </main>
    <footer><div className="footer-inner"><a className="brand" href="#"><span className="brand-mark"><Film size={18}/></span><span>Media<span className="brand-blue">Flow</span><small>URL VIDEO DOWNLOADER</small></span></a><p>Respect creators' rights and platform permissions. Use only with authorized or public content.</p><span>© {new Date().getFullYear()} MediaFlow</span></div></footer>
    {authMode && <div className="modal-backdrop" onClick={()=>setAuthMode(null)}><div className="auth-modal" onClick={e=>e.stopPropagation()}><button className="modal-close" onClick={()=>setAuthMode(null)}><X/></button><div className="auth-symbol"><LockKeyhole/></div><h2>{authMode==='login'?'Welcome back':'Create your account'}</h2><p>{authMode==='login'?'Sign in to continue to your workspace.':'Create an account to manage your processing jobs.'}</p><form onSubmit={authenticate}>{authMode==='register'&&<input required placeholder="Username" value={username} onChange={e=>setUsername(e.target.value)} minLength={2}/>}<input required type="email" placeholder="Email address" value={email} onChange={e=>setEmail(e.target.value)}/><input required type="password" placeholder="Password (minimum 10 characters)" value={password} onChange={e=>setPassword(e.target.value)} minLength={10}/><button className="primary-btn full" disabled={busy}>{busy?<Loader2 className="spin"/>:authMode==='login'?<LogIn/>:<UserPlus/>}{authMode==='login'?'Sign in':'Create account'}</button></form><div className="switch-auth">{authMode==='login'?"Don't have an account?":"Already registered?"} <button onClick={()=>setAuthMode(authMode==='login'?'register':'login')}>{authMode==='login'?'Create account':'Sign in'}</button></div>{error&&<p className="modal-error">{error}</p>}</div></div>}
  </div>
}
