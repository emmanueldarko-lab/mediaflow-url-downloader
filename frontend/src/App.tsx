import { useEffect, useState } from 'react'
import { ArrowRight, CheckCircle2, Clock3, Download, FileAudio, FileVideo, Film, History, Info, Link2, Loader2, LockKeyhole, LogIn, LogOut, Menu, ShieldCheck, Trash2, UploadCloud, UserPlus, X } from 'lucide-react'
import { api } from './api'

// On Vercel (without a custom VITE_API_URL), same-origin Python functions handle
// URL downloads but there is no persistent database for accounts/history.
const SERVERLESS_MODE = !import.meta.env.VITE_API_URL &&
  typeof window !== 'undefined' &&
  !['127.0.0.1', 'localhost'].includes(window.location.hostname)

type User = { id: string; email: string; username: string; role: string }
type FormatOption = { id: string; label: string; kind: 'video' | 'audio'; ext: string }
type VideoInfo = {
  available: boolean; platform?: string; title?: string; thumbnail?: string; creator?: string;
  duration?: number; view_count?: number; formats?: FormatOption[]; message?: string; reason?: string
}
type DownloadRecord = {
  id: string; url: string; platform: string; title: string; format_id: string;
  filename: string; status: string; error_message?: string; created_at?: string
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
  const [urlHistory, setUrlHistory] = useState<DownloadRecord[]>([])
  const [file, setFile] = useState<File | null>(null)
  const [format, setFormat] = useState('mp4')
  const [operation, setOperation] = useState('convert')
  const [authMode, setAuthMode] = useState<'login'|'register'|null>(null)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [username, setUsername] = useState('')
  const [view, setView] = useState<'home'|'downloads'|'jobs'>('home')
  const [mobileMenu, setMobileMenu] = useState(false)
  const [notice, setNotice] = useState('')

  useEffect(() => {
    if (SERVERLESS_MODE) return
    const token = localStorage.getItem('access_token')
    if (token) api.get('/auth/me').then(r => setUser(r.data)).catch(() => localStorage.removeItem('access_token'))
  }, [])
  async function loadHistory() {
    if (!user) return
    try { const r = await api.get('/processing/jobs'); setHistory(r.data.items || []) } catch { setError('Could not load your processing history.') }
  }
  async function loadUrlHistory() {
    if (!user) { setUrlHistory([]); return }
    try { const r = await api.get('/videos/history'); setUrlHistory(r.data.items || []) } catch { /* ignore */ }
  }
  useEffect(() => { loadHistory(); loadUrlHistory() }, [user])

  function resetUrlResult() { setVideoInfo(null); setFormatId('best'); setNotice(''); setError('') }
  function directUrl(targetUrl: string, quality: string) {
    const base = (api.defaults.baseURL || 'http://127.0.0.1:8000/api').replace(/\/$/, '')
    return `${base}/videos/download?url=${encodeURIComponent(targetUrl)}&format_id=${encodeURIComponent(quality)}`
  }
  async function logDirectDownload(targetUrl: string, quality: string, title = '', filename = '') {
    if (!user) return
    try { await api.post('/videos/history', { url: targetUrl, format_id: quality, title, filename }); await loadUrlHistory() } catch { /* download still proceeds */ }
  }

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
    // Anonymous users go straight to the native browser download (no signup/signin).
    if (!user) {
      setNotice('Starting your download...')
      window.location.href = directUrl(url, formatId)
      return
    }
    // Signed-in users use the authenticated POST so the download is saved in their history.
    setDownloading(true)
    try {
      const r = await api.post('/videos/download', { url, format_id: formatId }, { responseType: 'blob' })
      const disposition = String(r.headers['content-disposition'] || r.headers['x-download-filename'] || '')
      const match = disposition.match(/filename="?([^";]+)"?/i)
      const ext = formatId === 'audio_mp3' ? 'mp3' : 'mp4'
      const filename = match?.[1] || `${(videoInfo.title || 'video').replace(/[^A-Za-z0-9._-]+/g, '_')}.${ext}`
      const objectUrl = URL.createObjectURL(r.data)
      const anchor = document.createElement('a')
      anchor.href = objectUrl
      anchor.download = filename
      document.body.appendChild(anchor); anchor.click(); anchor.remove()
      // Defer revocation: revoking immediately can abort large MP4 downloads in some browsers.
      setTimeout(() => URL.revokeObjectURL(objectUrl), 60000)
      setNotice('Your download has started and was saved to your history.')
      await loadUrlHistory()
    } catch (e: any) {
      let message = 'Could not download this video. Try the direct download link below.'
      const data = e.response?.data
      if (data instanceof Blob) {
        try { message = (JSON.parse(await data.text()).detail) || message } catch { /* keep default */ }
      } else if (data?.detail) { message = data.detail }
      setError(message)
    } finally { setDownloading(false) }
  }

  function downloadAgain(item: DownloadRecord) {
    setError(''); setNotice('')
    logDirectDownload(item.url, item.format_id, item.title, item.filename)
    window.location.href = directUrl(item.url, item.format_id)
  }
  async function deleteRecord(id: string) {
    try { await api.delete(`/videos/history/${id}`); await loadUrlHistory() } catch { setError('Could not delete this record.') }
  }

  async function authenticate(e: React.FormEvent) {
    e.preventDefault(); setError(''); setBusy(true)
    try {
      const endpoint = authMode === 'register' ? '/auth/register' : '/auth/login'
      const payload = authMode === 'register' ? { email, password, username } : { email, password }
      const r = await api.post(endpoint, payload)
      localStorage.setItem('access_token', r.data.access_token)
      setUser(r.data.user); setAuthMode(null); setPassword(''); setNotice('You are signed in. Your downloads will now be saved.')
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
      setTimeout(() => URL.revokeObjectURL(objectUrl), 60000)
    } catch (e: any) { setError(e.response?.data?.detail || 'This file is not ready or is unavailable.') }
  }
  function signOut() { localStorage.removeItem('access_token'); setUser(null); setHistory([]); setUrlHistory([]); setNotice('Signed out.') }
  const nav = <><button onClick={() => {setView('home');setMobileMenu(false)}}>Home</button><button onClick={() => {setView('downloads');setMobileMenu(false)}}>My Downloads</button><button onClick={() => {setView('jobs');setMobileMenu(false)}}>Processing History</button><a href="#about" onClick={() => setMobileMenu(false)}>About</a></>
  return <div className="app-shell">
    <header className="topbar"><div className="nav-inner">
      <a className="brand" href="#" onClick={() => setView('home')}><span className="brand-mark"><Film size={21}/></span><span>Media<span className="brand-blue">Flow</span><small>URL VIDEO DOWNLOADER</small></span></a>
      <nav className="desktop-nav">{nav}</nav>
      <div className="nav-actions">{SERVERLESS_MODE ? <span className="secure-label"><ShieldCheck size={15}/> No signup required</span> : user ? <><span className="user-chip">{user.username || user.email}</span><button className="outline-btn" onClick={signOut}><LogOut size={16}/> Sign out</button></> : <><button className="text-btn" onClick={() => setAuthMode('login')}>Sign in</button><button className="primary-btn small" onClick={() => setAuthMode('register')}>Create account</button></>}
      <button className="menu-btn" onClick={() => setMobileMenu(!mobileMenu)}>{mobileMenu ? <X/> : <Menu/>}</button></div>
    </div>{mobileMenu && <div className="mobile-nav">{nav}</div>}</header>

    <main>
      {view === 'downloads' ? <section className="history-page">
        <div className="section-heading"><div><span className="eyebrow">YOUR DOWNLOADS</span><h1>Download history</h1><p>Your past URL downloads are saved when you are signed in.</p></div><button className="outline-btn" onClick={loadUrlHistory}><History size={16}/> Refresh</button></div>
        {SERVERLESS_MODE ? <div className="empty-state"><LockKeyhole/><h3>Download history needs a persistent backend</h3><p>URL downloads work here with no account. To save past downloads, connect a hosted FastAPI backend with VITE_API_URL.</p><button className="primary-btn" onClick={() => setView('home')}>Download a video</button></div> : !user ? <div className="empty-state"><LockKeyhole/><h3>Sign in to keep your past downloads</h3><p>You can download videos without an account. Sign in to save a history of what you downloaded.</p><button className="primary-btn" onClick={() => setAuthMode('login')}>Sign in</button></div> :
          urlHistory.length === 0 ? <div className="empty-state"><History/><h3>No downloads yet</h3><p>Your URL downloads will appear here once you download a video.</p><button className="primary-btn" onClick={() => setView('home')}>Download a video</button></div> :
          <div className="table-wrap"><table><thead><tr><th>Video</th><th>Platform</th><th>Quality</th><th>Status</th><th>Downloaded</th><th></th></tr></thead><tbody>{urlHistory.map(item=><tr key={item.id}>
            <td><div className="file-cell"><FileVideo size={18}/><span>{item.title || item.filename || item.url}</span></div></td>
            <td>{item.platform?.toUpperCase()}</td><td>{item.format_id?.toUpperCase()}</td>
            <td><span className={`status ${item.status.toLowerCase()}`}>{item.status}</span></td>
            <td>{item.created_at ? new Date(item.created_at).toLocaleString() : ''}</td>
            <td><button className="icon-btn" onClick={() => downloadAgain(item)} title="Download again"><Download size={17}/></button> <button className="icon-btn" onClick={() => deleteRecord(item.id)} title="Delete record"><Trash2 size={16}/></button></td>
          </tr>)}</tbody></table></div>}
      </section> : view === 'jobs' ? <section className="history-page">
        <div className="section-heading"><div><span className="eyebrow">YOUR WORKSPACE</span><h1>Processing history</h1><p>Review jobs created from your authorized media uploads.</p></div><button className="outline-btn" onClick={loadHistory}><History size={16}/> Refresh</button></div>
        {!user ? <div className="empty-state"><LockKeyhole/><h3>Sign in to view your history</h3><button className="primary-btn" onClick={() => setAuthMode('login')}>Sign in</button></div> :
          history.length === 0 ? <div className="empty-state"><History/><h3>No processing jobs yet</h3><p>Your jobs will appear here after you upload media.</p><button className="primary-btn" onClick={() => setView('home')}>Start processing</button></div> :
          <div className="table-wrap"><table><thead><tr><th>File</th><th>Operation</th><th>Format</th><th>Status</th><th>Created</th><th></th></tr></thead><tbody>{history.map(j=><tr key={j.id}><td><div className="file-cell"><FileVideo size={18}/><span>{j.original_filename}</span></div></td><td>{j.operation}</td><td>{j.output_format?.toUpperCase()}</td><td><span className={`status ${j.status.toLowerCase()}`}>{j.status}</span></td><td>{new Date(j.created_at).toLocaleString()}</td><td>{j.status==='COMPLETED' && <button className="icon-btn" onClick={()=>downloadJob(j.id)} title="Download"><Download size={17}/></button>}</td></tr>)}</tbody></table></div>}
      </section> : <>
        <section className="hero">
          <div className="hero-copy"><span className="eyebrow"><span className="pulse"></span> URL-ONLY VIDEO DOWNLOADER</span><h1>Paste a link.<br/><span>Save the video.</span></h1><p>Download YouTube and Facebook videos or audio using just the URL. No signup required — sign in only if you want to keep your past downloads.</p>
            <div className="trust-row"><span><ShieldCheck size={16}/> No signup to download</span><span><LockKeyhole size={16}/> Optional history</span></div>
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
                      {(videoInfo.formats || [{id:'best',label:'Best quality (MP4, H.264)',kind:'video',ext:'mp4'}]).map(f=><option key={f.id} value={f.id}>{f.label}</option>)}
                    </select>
                  </div>
                </div>
                <button className="primary-btn full" style={{marginTop:12}} onClick={downloadFromUrl} disabled={downloading || busy}>{downloading?<Loader2 className="spin"/>:<Download size={17}/>} {downloading?'Preparing your download...':'Download now'}</button>
                <div style={{marginTop:8,textAlign:'center'}}>
                  <a href={directUrl(url, formatId)} onClick={() => logDirectDownload(url, formatId, videoInfo.title || '')} style={{fontSize:11,color:'#2563eb',fontWeight:600}}>Direct download link (opens native save)</a>
                </div>
              </div> : videoInfo && <div className="result-box error-box"><Info size={18}/><div><strong>Video unavailable</strong><p>{videoInfo.reason || 'Could not read this link.'}</p></div></div>}
              <div className="platforms"><span>Recognized platforms</span><div><b className="yt">▶ YouTube</b><b className="fb">f Facebook</b></div></div>
              <p className="microcopy"><Info size={13}/> {SERVERLESS_MODE ? 'No MediaFlow signup. Downloads run directly on Vercel.' : `No account needed. ${user ? 'Downloads are saved to your history.' : 'Sign in to keep your past downloads.'}`}</p>
            </div>
            <div className="panel upload-panel"><div className="panel-title"><span className="panel-icon"><UploadCloud size={19}/></span><div><h3>Convert your own media</h3><p>Optional: convert a file or extract its audio</p></div></div>
              <form onSubmit={submitUpload}><label className="dropzone"><input type="file" accept="video/mp4,video/webm,video/quicktime,audio/mpeg,audio/wav,audio/mp4,.mp4,.webm,.mov,.mp3,.wav,.m4a" onChange={e=>setFile(e.target.files?.[0]||null)}/><UploadCloud size={25}/><strong>{file ? file.name : 'Choose a media file'}</strong><span>{file ? `${(file.size/1024/1024).toFixed(1)} MB selected` : 'MP4, WebM, MOV, MP3, WAV, M4A'}</span></label>
                <div className="form-row"><div><label className="field-label">Action</label><select value={operation} onChange={e=>setOperation(e.target.value)}><option value="convert">Convert format</option><option value="extract_audio">Extract audio</option></select></div><div><label className="field-label">Output format</label><select value={format} onChange={e=>setFormat(e.target.value)}>{(operation==='extract_audio'?['mp3','wav','m4a']:['mp4','webm','mov']).map(f=><option key={f}>{f}</option>)}</select></div></div>
                <button className="primary-btn full" type="submit" disabled={busy || downloading || SERVERLESS_MODE}>{busy?<Loader2 className="spin"/>:<FileAudio size={17}/>} {SERVERLESS_MODE?'Requires hosted backend':user?'Start processing':'Sign in to process'}</button></form>
                <p className="microcopy"><Info size={13}/> {SERVERLESS_MODE ? 'File conversion requires the full FastAPI backend (set VITE_API_URL).' : 'Only upload content you own or have permission to process.'}</p>
            </div>
          </div>
          {(error||notice) && <div className={`alert ${error?'alert-error':'alert-success'}`}>{error||notice}<button onClick={()=>{setError('');setNotice('')}}><X size={15}/></button></div>}
        </section>
        <section className="steps" id="about"><div className="section-heading centered"><span className="eyebrow">HOW IT WORKS</span><h2>Three steps to your video</h2><p>Just a link. No complicated setup.</p></div><div className="step-grid"><div><span>01</span><Link2/><h3>Paste URL</h3><p>Drop in a public YouTube or Facebook video link.</p></div><div><span>02</span><Clock3/><h3>Choose quality</h3><p>Preview the video and pick MP4 quality or MP3 audio.</p></div><div><span>03</span><Download/><h3>Download</h3><p>Save the file directly to your device. Sign in to save history.</p></div></div></section>
      </>}
    </main>
    <footer><div className="footer-inner"><a className="brand" href="#" onClick={() => setView('home')}><span className="brand-mark"><Film size={18}/></span><span>Media<span className="brand-blue">Flow</span><small>URL VIDEO DOWNLOADER</small></span></a><p>Respect creators' rights and platform permissions. Use only with authorized or public content.</p><span>© {new Date().getFullYear()} MediaFlow</span></div></footer>
    {authMode && <div className="modal-backdrop" onClick={()=>setAuthMode(null)}><div className="auth-modal" onClick={e=>e.stopPropagation()}><button className="modal-close" onClick={()=>setAuthMode(null)}><X/></button><div className="auth-symbol"><LockKeyhole/></div><h2>{authMode==='login'?'Welcome back':'Create your account'}</h2><p>{authMode==='login'?'Sign in to keep your download history.':'Create an account to save your past downloads.'}</p><form onSubmit={authenticate}>{authMode==='register'&&<input required placeholder="Username" value={username} onChange={e=>setUsername(e.target.value)} minLength={2}/>}<input required type="email" placeholder="Email address" value={email} onChange={e=>setEmail(e.target.value)}/><input required type="password" placeholder="Password (minimum 10 characters)" value={password} onChange={e=>setPassword(e.target.value)} minLength={10}/><button className="primary-btn full" disabled={busy}>{busy?<Loader2 className="spin"/>:authMode==='login'?<LogIn/>:<UserPlus/>}{authMode==='login'?'Sign in':'Create account'}</button></form><div className="switch-auth">{authMode==='login'?"Don't have an account?":"Already registered?"} <button onClick={()=>setAuthMode(authMode==='login'?'register':'login')}>{authMode==='login'?'Create account':'Sign in'}</button></div>{error&&<p className="modal-error">{error}</p>}</div></div>}
  </div>
}
