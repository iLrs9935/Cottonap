import { language, t, localize, isEnglish } from './locale.js'
import React, { useState, useEffect, useRef } from 'react'
import { createRoot } from 'react-dom/client'
import {
  House,
  Shirt,
  Map as MapIcon,
  FileBox,
  Palette,
  Sun,
  Sprout,
  Puzzle,
  Languages,
  RotateCw,
  SquareUser,
  Heart,
  Images,
  Camera,
  Gauge,
  Sparkles,
  MemoryStick,
  Cpu,
  Workflow,
  Moon,
  Blocks,
  Compass,
  PackageOpen,
  ArrowDownToLine,
  Settings2,
  Play,
  FolderOpen,
  Plus,
  ChevronDown,
  ChevronRight,
  Check,
  Search,
  Layers3,
  Download,
  RefreshCw,
  ExternalLink,
  Import,
  Square,
  Minus,
  X,
  SlidersHorizontal,
  Copy,
  Trash2,
  LoaderCircle,
  Pencil,
  Box,
  TriangleAlert,
  CircleCheck,
  FileSearch,
  CloudDownload,
  ArrowLeft,
  ArrowRight,
  Tags,
  LogIn,
  LogOut,
  CircleAlert,
  Folder,
  UserRound,
  MonitorCog,
  MoreHorizontal,
  Link2,
  Globe,
  ArrowUpRight,
  Flame,
  ShieldCheck,
} from 'lucide-react'
import landscape from './cottage.webp'
import tabby from './cat.webp'
import sampleSkin from './mianmian.png'
import logo from './cottonap.png'
import b0 from './block0.png'
import b1 from './block1.png'
import b2 from './block2.png'
import b3 from './block3.png'
function cottonElement(type, props, ...children) {
  if (typeof type === 'string' || type === React.Fragment) [props, children] = localize(type, props, children)
  return React.createElement(type, props, ...children)
}
const blocks = [b0, b1, b2, b3]
const loaders = { neoforge: 'NeoForge', forge: 'Forge', fabric: 'Fabric', quilt: 'Quilt', vanilla: '原版' }
const nav = {
  home: [House, '游戏主页'],
  mods: [Blocks, '模组管理'],
  optimize: [Gauge, '自动优化'],
  shots: [Images, '游戏截图'],
  center: [CloudDownload, '下载中心'],
  appearance: [Shirt, '角色外观'],
  mod: [Puzzle, 'Mod'],
  datapack: [FileBox, '数据包'],
  resourcepack: [Palette, '资源包'],
  shader: [Sun, '光影包'],
  world: [MapIcon, '地图'],
  modpack: [PackageOpen, '整合包'],
  jobs: [ArrowDownToLine, '下载任务'],
  settings: [Settings2, '设置'],
}
const resources = ['datapack', 'resourcepack', 'shader', 'world']
const browse = ['mod', 'modpack', ...resources]
const needsGame = ['mod', 'mods', 'shots', 'optimize', 'appearance', ...resources]
const cat = {
  library: '前置库',
  optimization: '性能优化',
  utility: '实用工具',
  decoration: '建筑装饰',
  worldgen: '世界生成',
  technology: '科技机械',
  adventure: '冒险',
  equipment: '装备',
  magic: '魔法',
  mobs: '生物',
  food: '食物',
  storage: '仓储',
  transportation: '交通',
  social: '社交',
  challenging: '高难度',
  lightweight: '轻量',
  quests: '任务',
  multiplayer: '多人',
  kitchen_sink: '综合',
  combat: '战斗',
}
const packcats = [
  'adventure',
  'challenging',
  'lightweight',
  'magic',
  'multiplayer',
  'optimization',
  'quests',
  'technology',
]
const count = (n) =>
  isEnglish()
    ? new Intl.NumberFormat('en', { notation: 'compact' }).format(n)
    : n >= 1e8
      ? (n / 1e8).toFixed(1) + ' 亿'
      : n >= 1e4
        ? (n / 1e4).toFixed(1) + ' 万'
        : n.toLocaleString()
const size = (n) => (n < 1048576 ? Math.ceil(n / 1024) + ' KB' : (n / 1048576).toFixed(1) + ' MB')
const ask = async (method, args = {}) => {
  const r = await window.pywebview.api.call(method, args)
  if (!r.ok) throw new Error(r.error)
  return r.value
}
function Select({ value, onChange, children, className = '', title }) {
  return (
    <label className={'select ' + className} title={title}>
      <select aria-label={title} value={value} onChange={(e) => onChange(e.target.value)}>
        {children}
      </select>
      <ChevronDown size={14} />
    </label>
  )
}
function Icon({ icon: I, title, onClick, disabled = false, className = '' }) {
  return (
    <button
      type="button"
      aria-label={title}
      title={title}
      className={'icon ' + className}
      disabled={disabled}
      onClick={onClick}
    >
      <I />
    </button>
  )
}
function Empty({ icon: I = Box, text, children }) {
  return (
    <div className="empty">
      <I size={32} />
      <b>{text}</b>
      {children}
    </div>
  )
}
function Wait({ text = '正在加载…' }) {
  return (
    <div className="empty">
      <LoaderCircle className="spin" />
      {text}
    </div>
  )
}
function SearchBar({ value, onChange, placeholder }) {
  return (
    <div className="search">
      <Search />
      <input placeholder={placeholder} value={value} onChange={(e) => onChange(e.target.value)} />
      {value && <Icon icon={X} title="清空" onClick={() => onChange('')} />}
    </div>
  )
}
function Picture({ url, fallback: I = Box }) {
  const [bad, fail] = useState(false)
  return (
    <span className="picture">
      {url && !bad ? <img loading="lazy" src={url} onError={() => fail(true)} /> : <I />}
    </span>
  )
}
function Modal({ close, title, children, wide = false }) {
  const dialogRef = useRef(null)
  useEffect(() => {
    const prior = document.activeElement
    const root = dialogRef.current
    if (!root.contains(prior)) root.querySelector('button')?.focus({ preventScroll: true })
    return () => {
      if (prior?.isConnected) prior.focus({ preventScroll: true })
    }
  }, [])
  useEffect(() => {
    const esc = (e) => {
      if (e.key === 'Tab') {
        const controls = dialogRef.current.querySelectorAll(
          'button:enabled,select:enabled,input:enabled,textarea:enabled,summary,a[href]',
        )
        const first = controls[0],
          last = controls[controls.length - 1]
        if (e.shiftKey && document.activeElement === first) {
          e.preventDefault()
          last?.focus()
        }
        if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault()
          first?.focus()
        }
      }
      if (e.key === 'Escape') close()
    }
    document.addEventListener('keydown', esc)
    return () => document.removeEventListener('keydown', esc)
  }, [close])
  return (
    <div
      className="veil"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) close()
      }}
    >
      <section
        ref={dialogRef}
        aria-modal="true"
        role="dialog"
        aria-label={title}
        className={'modal ' + (wide ? 'wide' : '')}
      >
        <div className="row">
          <h2>{title}</h2>
          <Icon title="关闭" icon={X} onClick={close} />
        </div>
        {children}
      </section>
    </div>
  )
}
function NewInstance({ call, close, update, show, version, initialLoader, resume }) {
  const [values, set] = useState({
    mc: version || '1.21.1',
    loader: initialLoader || 'neoforge',
    name: '',
    build: '',
  })
  const [releases, list] = useState(version ? [version] : ['1.21.1', '1.20.1', '1.19.2', '1.18.2'])
  useEffect(() => {
    ask('releases')
      .then((rows) => list([...new Set([...rows, ...(version ? [version] : [])])]))
      .catch(() => {})
  }, [])
  const patch = (k) => (v) => set({ ...values, [k]: v })
  const submit = async (e) => {
    e.preventDefault()
    const r = await call('create', {
      ...values,
      name: values.name.trim() || values.mc + ' · ' + t(loaders[values.loader]),
    })
    if (r) {
      update(r)
      if (resume) show(resume)
      else close()
    }
  }
  return (
    <form onSubmit={submit}>
      <label>
        实例名称
        <input
          autoFocus
          placeholder={values.mc + ' · ' + t(loaders[values.loader])}
          value={values.name}
          onChange={(e) => patch('name')(e.target.value)}
        />
      </label>
      <div className="row pair">
        <label>
          游戏版本
          <Select value={values.mc} onChange={patch('mc')}>
            {releases.map((v) => (
              <option key={v}>{v}</option>
            ))}
          </Select>
        </label>
        <label>
          模组加载器
          <Select value={values.loader} onChange={patch('loader')}>
            {Object.entries(loaders)
              .filter(([v]) => v !== 'vanilla')
              .map(([v, n]) => (
                <option key={v} value={v}>
                  {n}
                </option>
              ))}
          </Select>
        </label>
      </div>
      <label>
        加载器版本
        <input
          placeholder="留空使用推荐版本"
          value={values.build}
          onChange={(e) => patch('build')(e.target.value)}
        />
      </label>
      <p>新实例拥有独立的模组、配置和存档目录。首次启动时自动准备游戏文件。</p>
      <footer>
        <button type="button" onClick={close}>
          取消
        </button>
        <button className="primary">
          <Plus />
          创建实例
        </button>
      </footer>
    </form>
  )
}
function SleepingCat() {
  const [pet, touch] = useState(0)
  useEffect(() => {
    if (!pet) return
    const timer = setTimeout(() => touch(0), 1200)
    return () => clearTimeout(timer)
  }, [pet])
  return (
    <div className="spacer nook">
      <button className="tabby" aria-label="摸摸小猫" title="摸摸棉棉" onClick={() => touch((n) => n + 1)}>
        <img src={tabby} alt="" draggable="false" />
        {pet > 0 && <Heart key={pet} fill="currentColor" aria-hidden="true" />}
      </button>
    </div>
  )
}

function App() {
  const [app, update] = useState(null),
    [page, go] = useState('home'),
    [dialog, show] = useState(null),
    [toast, say] = useState(null)
  const [jobs, setJobs] = useState([]),
    [running, run] = useState([]),
    [rev, refresh] = useState(0),
    [fatal, fail] = useState('')
  const timer = useRef(),
    last = useRef('')
  const [source, setSource] = useState('modrinth')
  const [dictionary, setDictionary] = useState(null)
  const [updates, setUpdates] = useState({ status: 'idle' })
  const [settingsTab, openTab] = useState('内存与光影')
  const settings = (v = '内存与光影') => {
    openTab(v)
    go('settings')
  }
  const message = (text, error = false) => {
    clearTimeout(timer.current)
    say({ text, error })
    timer.current = setTimeout(() => say(null), error ? 7500 : 3200)
  }
  const call = async (method, a) => {
    try {
      return await ask(method, a)
    } catch (e) {
      message(e.message, true)
      return null
    }
  }
  const close = () => show(null)
  const sync = async (force = false) => {
    const data = await call(force ? 'refresh' : 'state')
    if (data) {
      update(data)
      refresh((r) => r + 1)
    }
  }
  useEffect(() => {
    let interval
    const poll = async () => {
      try {
        const p = await ask('poll'),
          job = p.jobs[0]
        setJobs(p.jobs)
        if (p.updates) setUpdates(p.updates)
        run(p.running)
        setDictionary(p.dictionary)
        if (job && last.current !== job.id + job.status) {
          last.current = job.id + job.status
          if (job.status !== 'running') {
            message(job.detail, job.status === 'error')
            await sync()
          }
        }
      } catch {}
    }
    const start = async () => {
      try {
        update(await ask('state'))
        poll()
        interval = setInterval(poll, 650)
      } catch (e) {
        fail(e.message)
      }
    }
    if (window.pywebview?.api?.call) start()
    else window.addEventListener('pywebviewready', start, { once: true })
    return () => {
      clearInterval(interval)
      window.removeEventListener('pywebviewready', start)
    }
  }, [])
  const win = (action) => call('window', { action })
  language(app?.config.language || 'zh')
  const controls = (
    <div className="frame">
      <Icon title="最小化" icon={Minus} onClick={() => win('min')} />
      <Icon title="最大化或还原" icon={Square} onClick={() => win('max')} />
      <Icon title="关闭窗口" icon={X} onClick={() => win('close')} />
    </div>
  )
  if (!app)
    return (
      <div className="waiting">
        {controls}
        {fatal ? <Empty text={fatal} /> : <Wait text="正在读取游戏实例…" />}
      </div>
    )
  const items = app.instances,
    inst = items.find((i) => i.key === app.config.active),
    key = inst?.key
  const active = items.indexOf(inst),
    busy = jobs[0]?.status === 'running',
    player = app.account || app.config.player
  const select = async (k) => {
    const data = await call('choose', { key: k })
    if (data) update(data)
    return data
  }
  const folder = (type, k = key) => call('folder', { type, key: k })
  const task = async (method, args = {}) => {
    const id = await call(method, { key, ...args })
    if (id) {
      close()
      message('已加入任务 · ' + (method === 'launch' ? '启动游戏' : '请在下载任务中查看进度'))
    }
    return id
  }
  const edit = async (edit) => {
    const data = await call('edit', { key, edit })
    if (data) {
      await sync()
      return data
    }
  }
  const preset = async (name) => {
    if (name !== inst.preset && (await edit({ action: 'switch', name }))) message('已切换到「' + name + '」')
  }
  const pick = async (kind) => {
    const result = await call('pick', { key, kind })
    if (result) {
      message('正在导入…')
      close()
    }
  }
  const launch = () =>
    inst.local && !app.account && player === 'Player' ? show({ type: 'identity' }) : task('launch')
  const inCenter = page === 'mods' || browse.includes(page)
  const ctx = {
    updates,
    setUpdates,
    dictionary: dictionary || app.dictionary,
    setDictionary,
    source,
    settings,
    setSource,
    app,
    update,
    inst,
    go,
    call,
    task,
    show,
    close,
    folder,
    message,
    select,
    edit,
    pick,
    rev,
    sync,
    busy,
    preset,
    running,
  }
  const navItem = (k) => {
    let [I, n] = nav[k]
    const selected = page === k || (k === 'mod' && page === 'mods')
    return (
      <button
        key={k}
        aria-current={selected ? 'page' : undefined}
        className={'nav ' + (selected ? 'active' : '')}
        onClick={() =>
          k === 'settings'
            ? settings(updates.newer ? '语言与更新' : undefined)
            : go(k === 'center' ? 'mod' : k)
        }
      >
        <I />
        {n}
        {k === 'jobs' && busy && <i className="dot" />}
        {k === 'settings' && updates.newer && <i className="dot" title="有新版本" />}
      </button>
    )
  }
  const add = (
    <button onClick={() => show({ type: 'new' })}>
      <Plus />
      新建实例
    </button>
  )
  const home = (
    <div className="hero">
      <h1 className="welcome">
        <span>欢迎回家，</span>
        <span>棉棉已经等你很久了。</span>
      </h1>
      <div className="heroControls" role="group" aria-label="当前游戏">
        {inst ? (
          <>
            <button
              className="chooseGame"
              onClick={() => show({ type: 'library' })}
              aria-label="选择游戏实例"
              aria-haspopup="dialog"
              title={inst.name + ' · 管理实例'}
            >
              <img className="block" src={blocks[active % 4]} alt="" draggable="false" />
              <div className="left">
                <b translate="no">{inst.name}</b>
                <p>
                  {inst.mc} <em /> {loaders[inst.loader]}
                </p>
              </div>
              <ChevronDown />
            </button>
            <div className="glass">
              <Layers3 />
              <Select title="切换模组预设" value={inst.preset} onChange={preset}>
                {inst.sets.map((n) => (
                  <option key={n}>{n}</option>
                ))}
              </Select>
            </div>
            <button
              className="primary play"
              disabled={busy || running.includes(key) || (inst.loader === 'vanilla' && !inst.version)}
              title={inst.loader === 'vanilla' && !inst.version ? '仅支持启动已安装的原版实例' : undefined}
              onClick={launch}
            >
              <Play fill="currentColor" />
              {running.includes(key) ? '运行中' : '启动游戏'}
            </button>
          </>
        ) : (
          <>
            <button onClick={() => settings('账号与环境')}>
              <FolderOpen />
              选择游戏目录
            </button>
            <button onClick={() => go('modpack')}>
              <PackageOpen />
              浏览整合包
            </button>
            <button className="primary" onClick={() => show({ type: 'new' })}>
              <Plus />
              新建实例
            </button>
          </>
        )}
      </div>
    </div>
  )
  const chooseGame = async (k) => {
    if (k === key || (await select(k))) close()
  }
  const library = dialog?.type === 'library' && (
    <Modal title="游戏实例" wide close={close}>
      <div className="row libraryBar">
        {inst ? (
          <div className="actions meta" title="启动时重新计算 JVM 内存">
            <MemoryStick /> {app.config.ramAuto ? '自动' : '上限'} {inst.heap.maximum / 1024} GB
          </div>
        ) : (
          <span>未找到游戏实例</span>
        )}
        <div className="actions">
          <Icon title="刷新实例" icon={RefreshCw} onClick={() => sync(true)} />
          {add}
        </div>
      </div>
      <div className="instanceList">
        {items.map((i, n) => (
          <div key={i.key} className={'instance ' + (key === i.key ? 'current' : '')}>
            <button className="instanceMain" onClick={() => chooseGame(i.key)} title={'切换到 ' + i.name}>
              <img className="block" src={blocks[n % 4]} alt="" draggable="false" />
              <div className="left">
                <b translate="no">{i.name}</b>
                <p>
                  {i.mc}
                  <em /> {loaders[i.loader]} {i.build}
                </p>
              </div>
            </button>
            <div className="instData">
              <Blocks />
              {i.enabled} 个模组
            </div>
            <div className="instStatus">
              {running.includes(i.key) ? (
                <span className="chip green">运行中</span>
              ) : i.key === key ? (
                <span className="selected">
                  <Check />
                  当前
                </span>
              ) : (
                <button className="link" onClick={() => chooseGame(i.key)}>
                  切换
                </button>
              )}
            </div>
            <Icon title="打开实例文件夹" icon={FolderOpen} onClick={() => folder('game', i.key)} />
            <Icon
              title="实例详情"
              icon={MoreHorizontal}
              onClick={() => show({ type: 'instance', item: i })}
            />
          </div>
        ))}
      </div>
    </Modal>
  )
  return (
    <div className="app" style={{ '--scene': 'url(' + landscape + ')' }} data-page={page}>
      <aside className={inCenter ? 'downloadNav' : ''}>
        <div className="brand pywebview-drag-region">
          <img src={logo} alt="" />
          <strong>
            Cottonap <span>· 棉眠</span>
          </strong>
        </div>
        {inCenter ? (
          <>
            <button className="nav backHome" onClick={() => go('home')}>
              <ArrowLeft />
              游戏主页
            </button>
            <div className="caption">社区资源</div>
            <div className="navGroup">{browse.map(navItem)}</div>
            <div className="spacer" />
            {navItem('jobs')}
          </>
        ) : (
          <>
            <div className="navGroup">
              {['home', 'center', 'appearance', 'optimize', 'shots'].map(navItem)}
            </div>
            <div className="caption">工具</div>
            {navItem('jobs')}
            <SleepingCat />
          </>
        )}
        {busy && !inCenter && (
          <button onClick={() => go('jobs')} className="miniTask">
            <LoaderCircle className="spin" />
            <span>{jobs[0].name}</span>
          </button>
        )}
        {navItem('settings')}
        <button className="user" onClick={() => settings('账号与环境')} title="账号与设置">
          <div className="face">
            <UserRound />
          </div>
          <div className="left">
            <b translate="no">{player}</b>
            <p>{app.account ? 'Microsoft 账号' : '离线账号'}</p>
          </div>
          <ChevronRight />
        </button>
      </aside>
      <main>
        <header
          className="pywebview-drag-region"
          onDoubleClick={(e) => {
            if (e.target === e.currentTarget) win('max')
          }}
        >
          {page !== 'home' && <h2>{inCenter ? '下载中心' : nav[page][1]}</h2>}
          {(page === 'mod' || page === 'mods') && (
            <div className="sourceTabs modTabs">
              <button aria-pressed={page === 'mod'} onClick={() => go('mod')}>
                探索模组
              </button>
              <button aria-pressed={page === 'mods'} onClick={() => go('mods')}>
                模组管理
              </button>
            </div>
          )}
          {needsGame.includes(page) && inst && (
            <div className="switcher" onMouseDown={(e) => e.stopPropagation()}>
              <img src={blocks[active % 4]} alt="" />
              <Select value={key} title="选择游戏实例" onChange={select}>
                {items.map((i) => (
                  <option translate="no" key={i.key} value={i.key}>
                    {i.name}
                  </option>
                ))}
              </Select>
            </div>
          )}
          <div className="spacer" />
          {busy && (
            <button className="busy" onClick={() => go('jobs')}>
              <LoaderCircle className="spin" />
              任务进行中
            </button>
          )}
          {controls}
        </header>
        <div className="scroll" key={page}>
          <div className="content">
            {page === 'home' ? (
              home
            ) : !inst && page !== 'mod' && needsGame.includes(page) ? (
              <Empty text="先创建或选择一个游戏实例">{add}</Empty>
            ) : page === 'appearance' ? (
              <Appearance {...ctx} key={key} />
            ) : page === 'shots' ? (
              <Screenshots {...ctx} key={key} />
            ) : page === 'mods' ? (
              <Mods {...ctx} key={key} />
            ) : page === 'optimize' ? (
              <Optimizer {...ctx} jobs={jobs} key={key} />
            ) : browse.includes(page) ? (
              <Market
                {...ctx}
                key={key + page}
                kind={page}
                source={page === 'world' ? 'curseforge' : source}
              />
            ) : page === 'jobs' ? (
              <Jobs {...ctx} jobs={jobs} />
            ) : (
              <Settings {...ctx} initial={settingsTab} key={settingsTab} />
            )}
          </div>
        </div>
      </main>
      {library}
      {dialog?.type === 'new' && (
        <Modal title="新建游戏实例" close={close}>
          <NewInstance
            {...ctx}
            version={dialog.version}
            initialLoader={dialog.initialLoader}
            resume={dialog.resume}
          />
        </Modal>
      )}
      {dialog?.type === 'identity' && (
        <Modal title="确认游戏账号" close={close}>
          <p>
            即将以默认离线昵称 Player 启动「{inst.name}
            」。如果先前使用了其他账号或昵称，已有世界可能显示不同的背包和位置。
          </p>
          <p>棉眠不会读取其他启动器的登录凭据。</p>
          <footer>
            <button onClick={() => task('launch')}>以 Player 启动</button>
            <button
              className="primary"
              onClick={() => {
                close()
                settings('账号与环境')
              }}
            >
              设置账号
            </button>
          </footer>
        </Modal>
      )}
      {dialog?.type === 'instance' && <InstanceDialog {...ctx} item={dialog.item} />}
      {dialog?.type === 'resource' && <ResourceDetail {...ctx} {...dialog} />}
      {dialog?.type === 'detail' && <Detail {...ctx} {...dialog} />}
      {toast && (
        <div className={'toast ' + (toast.error ? 'bad' : '')} onClick={() => say(null)}>
          {toast.error ? <CircleAlert /> : <CircleCheck />}
          <span>{toast.text}</span>
          <X />
        </div>
      )}
    </div>
  )
}
function ShotImage({ id, item, large = false }) {
  const root = useRef(null)
  const [result, set] = useState(null)
  const [error, fail] = useState('')
  const { name, stamp } = item
  useEffect(() => {
    let alive = true
    const load = () =>
      ask('screenshot', { key: id, name, stamp, large })
        .then((data) => {
          if (alive) set(data)
        })
        .catch((e) => {
          if (alive) fail(e.message)
        })
    let observer
    // WebView2 can defer IntersectionObserver until its next visible frame.
    const bounds = root.current.getBoundingClientRect()
    if (large || (bounds.top < window.innerHeight + 60 && bounds.bottom > -60)) load()
    else {
      observer = new IntersectionObserver(
        (entries) => {
          if (entries[0].isIntersecting && alive) {
            observer.disconnect()
            load()
          }
        },
        { rootMargin: '60px' },
      )
      observer.observe(root.current)
    }
    return () => {
      alive = false
      observer?.disconnect()
    }
  }, [id, name, stamp, large])
  return (
    <span ref={root} className="shotImage">
      {error ? (
        <span className="shotError" title={error}>
          <Images />
          {large ? error : '暂时无法预览'}
        </span>
      ) : result ? (
        <img src={result.url} title={result.width + ' × ' + result.height} alt={name} draggable="false" />
      ) : (
        <LoaderCircle className="spin" />
      )}
    </span>
  )
}

function Screenshots({ inst, folder }) {
  const [items, list] = useState(null)
  const [error, fail] = useState('')
  const [revision, refresh] = useState(0)
  const [page, setPage] = useState(0)
  const [selected, open] = useState(null)
  const top = useRef(null)
  const perPage = 12
  const pages = Math.max(Math.ceil((items?.length || 0) / perPage), 1)
  const current = Math.min(page, pages - 1)
  const index = items?.findIndex((i) => i.name === selected) ?? -1
  const item = items?.[index]
  const turn = (p) => {
    setPage(p)
    top.current?.scrollIntoView({ block: 'start' })
  }
  const step = (n) => {
    if (!items?.[n]) return
    if (Math.floor(n / perPage) !== current) turn(Math.floor(n / perPage))
    open(items[n].name)
  }
  useEffect(() => {
    let alive = true
    const scan = () => refresh((n) => n + 1)
    window.addEventListener('focus', scan)
    ask('screenshots', { key: inst.key })
      .then((rows) => {
        if (!alive) return
        fail('')
        list(rows)
        open((prev) => (rows.some((row) => row.name === prev) ? prev : null))
      })
      .catch((e) => {
        if (alive) {
          fail(e.message)
          list([])
          open(null)
        }
      })
    return () => {
      alive = false
      window.removeEventListener('focus', scan)
    }
  }, [inst.key, revision])
  useEffect(() => {
    if (!item) return
    const arrow = (e) => {
      if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
        e.preventDefault()
        step(index + (e.key === 'ArrowLeft' ? -1 : 1))
      }
    }
    document.addEventListener('keydown', arrow)
    return () => document.removeEventListener('keydown', arrow)
  }, [index, items, current])
  const reveal = () => folder('screenshots')
  return (
    <>
      <div ref={top} className="row shotTools">
        <div className="actions">
          <b>{items ? items.length + ' 张截图' : '本地相册'}</b>
          <span>
            在游戏中按 <kbd>F2</kbd> 截图
          </span>
        </div>
        <div className="actions">
          <Icon icon={RefreshCw} title="刷新截图" onClick={() => refresh((n) => n + 1)} />
          <button onClick={reveal}>
            <FolderOpen />
            打开截图文件夹
          </button>
        </div>
      </div>
      {!items ? (
        <Wait text="正在读取截图…" />
      ) : error ? (
        <Empty icon={CircleAlert} text={error} />
      ) : items.length === 0 ? (
        <Empty icon={Camera} text="这个实例还没有截图" />
      ) : (
        <>
          <div className="album">
            {items.slice(current * perPage, (current + 1) * perPage).map((row) => (
              <button
                key={row.name + row.stamp}
                className="shotCard"
                onClick={() => open(row.name)}
                title={row.name}
                aria-label={'预览 ' + row.name}
              >
                <ShotImage id={inst.key} item={row} />
                <span className="row">
                  <time>{row.date}</time>
                  <small>{size(row.bytes)}</small>
                </span>
              </button>
            ))}
          </div>
          {pages > 1 && (
            <div className="actions shotPages">
              <Icon
                title="上一页"
                icon={ArrowLeft}
                disabled={current === 0}
                onClick={() => turn(current - 1)}
              />
              <span>
                {current + 1} / {pages}
              </span>
              <Icon
                title="下一页"
                icon={ArrowRight}
                disabled={current === pages - 1}
                onClick={() => turn(current + 1)}
              />
            </div>
          )}
        </>
      )}
      {item && (
        <Modal close={() => open(null)} title={item.name} wide>
          <div className="shotViewer">
            <ShotImage key={item.name + item.stamp} id={inst.key} item={item} large />
            <div className="row">
              <span>
                {item.date} · {size(item.bytes)}
              </span>
              <div className="actions">
                <Icon
                  title="上一张"
                  icon={ArrowLeft}
                  disabled={index === 0}
                  onClick={() => step(index - 1)}
                />
                <span aria-live="polite">
                  {index + 1} / {items.length}
                </span>
                <Icon
                  title="下一张"
                  icon={ArrowRight}
                  disabled={index === items.length - 1}
                  onClick={() => step(index + 1)}
                />
              </div>
              <button onClick={reveal}>
                <FolderOpen />
                打开截图文件夹
              </button>
            </div>
          </div>
        </Modal>
      )}
    </>
  )
}
function InstanceDialog({ item: i, inst, close, select, folder, go, task, busy }) {
  return (
    <Modal title="实例详情" close={close}>
      <h3 translate="no">{i.name}</h3>
      <p>
        Minecraft {i.mc} · {loaders[i.loader]} {i.build} · Java {i.java}
      </p>
      <p>
        {i.local ? 'PCL / 本地版本目录' : '棉眠独立实例'} ·{' '}
        {i.version
          ? '已配置游戏版本'
          : i.loader === 'vanilla'
            ? '仅支持启动已安装的原版实例'
            : '首次启动将下载运行文件'}
      </p>
      <p className="path">{i.path}</p>
      <div className="actions wrap">
        <button onClick={() => folder('game', i.key)}>
          <Folder />
          实例文件夹
        </button>
        <button onClick={() => folder('logs', i.key)}>
          <FileSearch />
          游戏日志
        </button>
        {!i.local && i.loader !== 'vanilla' && (
          <button disabled={busy} onClick={() => task('prepare', { key: i.key })}>
            <CloudDownload />
            准备或修复
          </button>
        )}
      </div>
      <footer>
        <button
          className="primary"
          onClick={async () => {
            await select(i.key)
            close()
            go('mods')
          }}
        >
          <Blocks />
          切换并管理模组
        </button>
      </footer>
    </Modal>
  )
}
function Optimizer({ inst, app, go, settings, task, rev, busy, running, jobs }) {
  const [snapshot, set] = useState(null)
  const [catalog, list] = useState(null)
  const [checked, choose] = useState([])
  const [refresh, reload] = useState(0)
  const [error, fail] = useState('')
  const [pending, send] = useState(false)
  const [expanded, expand] = useState(false)
  const live = running.includes(inst.key)
  useEffect(() => {
    let valid = true
    set(null)
    list(null)
    choose([])
    fail('')
    async function inspect() {
      try {
        const local = await ask('optimization', { key: inst.key })
        if (!valid) return
        set(local)
        const res = await ask('recommend', { key: inst.key, stamp: local.stamp })
        if (!valid) return
        list(res)
        choose(res.options.map((o) => o.id))
      } catch (e) {
        if (valid) fail(e.message)
      }
    }
    inspect()
    return () => {
      valid = false
    }
  }, [inst.key, rev, refresh, live])
  const installed = snapshot?.installed || []
  const enabled = installed.filter((o) => o.enabled)
  const candidates = catalog?.options || []
  const selected = candidates.filter((o) => checked.includes(o.id))
  const locked = snapshot?.running || live
  const icons = {
    渲染: MonitorCog,
    内存: MemoryStick,
    显存: Cpu,
    逻辑: Workflow,
    后台: Moon,
    区块: Blocks,
    网络: Globe,
  }
  const install = async () => {
    if (!selected.length || pending || busy || locked) return
    send(true)
    try {
      await task('optimize', {
        key: inst.key,
        stamp: snapshot.stamp,
        selected: Object.fromEntries(selected.map((o) => [o.id, o.release])),
      })
    } finally {
      send(false)
    }
  }
  const mark = (o) => {
    const Glyph = icons[o.area] || Sparkles
    return (
      <span className="optIcon" data-area={o.area}>
        <Glyph />
      </span>
    )
  }
  const title = (o) => (
    <div className="left">
      <b title={o.name}>
        {!isEnglish() && o.zh && (
          <>
            {o.zh} <span>·</span>{' '}
          </>
        )}
        {o.name}
      </b>
      <p>
        {o.area} · {o.benefit}
      </p>
    </div>
  )
  const last = jobs.find((j) => j.name === '自动优化 · ' + inst.name)
  return (
    <div className="optimize">
      <section className="optBanner">
        <div className="optTitle">
          <div className="eyebrow">
            <Layers3 />
            {loaders[inst.loader]} {inst.mc}
            <em />
            {snapshot?.preset || inst.preset}
          </div>
          <h2>{snapshot ? <>已启用 {enabled.length} 个优化模组</> : '正在识别本地模组…'}</h2>
          <p>
            {inst.loader === 'vanilla'
              ? '原版游戏无法加载模组。'
              : locked
                ? '游戏运行中，可查看建议。退出游戏后重新扫描即可安装。'
                : '根据游戏版本和加载器匹配正式版，保留已停用的模组。'}
          </p>
        </div>
        <button onClick={() => reload((r) => r + 1)} disabled={busy || (!snapshot && !error)}>
          <RefreshCw />
          重新扫描
        </button>
      </section>
      <details className="policy" open={expanded} onToggle={(e) => expand(e.currentTarget.open)}>
        <summary>
          <ShieldCheck />
          防重复清理{' '}
          <span>
            {app.config.shaderCleanup ? '内存保护已开启' : '内存清理已关闭'} ·{' '}
            {app.config.vramCleanup ? '显存保护已开启' : '显存清理已关闭'}
          </span>
          <ChevronDown />
        </summary>
        <div>
          <p>
            准备清理前先读取 JVM 计数器。
            {enabled.some((o) => o.area === '内存' && !o.inferred)
              ? '检测到内存优化模组，若 10 秒内'
              : '若 5 秒内'}
            已经回收就跳过。读取失败时保留常规冷却时间。
          </p>
          <p>
            上次未发现闲置显存时，{enabled.some((o) => o.area === '显存' && !o.inferred) ? '5' : '3'}{' '}
            分钟内跳过重复检查。显存紧张时仍会检查。清理结果可在「下载任务」查看。
          </p>
          <button className="link" onClick={() => settings()}>
            调整清理设置
            <ChevronRight />
          </button>
        </div>
      </details>
      {error && (
        <p className="warning" role="alert">
          {error}
        </p>
      )}
      {last && (
        <button
          className={'optProgress ' + (last.status === 'error' ? 'warning' : '')}
          onClick={() => go('jobs')}
        >
          {last.status === 'running' ? <LoaderCircle className="spin" /> : <FileSearch />}
          {last.detail}
          <ChevronRight />
        </button>
      )}
      {snapshot && (
        <>
          <div className="row sectionTitle">
            <h3>推荐安装{catalog && <small>{candidates.length}</small>}</h3>
            {candidates.length > 0 && (
              <div className="actions">
                <button
                  className="link"
                  onClick={() =>
                    choose(selected.length === candidates.length ? [] : candidates.map((o) => o.id))
                  }
                >
                  {selected.length === candidates.length ? '取消全选' : '全部选择'}
                </button>
                <button
                  className="primary"
                  disabled={!selected.length || busy || pending || locked}
                  onClick={install}
                >
                  <Download />
                  一键安装{selected.length > 0 ? ' (' + selected.length + ')' : ''}
                </button>
              </div>
            )}
          </div>
          {!catalog && !error && (
            <div className="optNotice">
              <LoaderCircle className="spin" />
              正在匹配 Modrinth 正式版…
            </div>
          )}
          {catalog && (
            <>
              <div className="optList">
                {candidates.map((o) => (
                  <label className="optRow" key={o.id}>
                    <input
                      type="checkbox"
                      aria-label={'安装 ' + o.name}
                      checked={checked.includes(o.id)}
                      onChange={(e) =>
                        choose(e.target.checked ? [...checked, o.id] : checked.filter((k) => k !== o.id))
                      }
                    />
                    {mark(o)}
                    {title(o)}
                    <span className="optVersion" title={o.version}>
                      {o.version}
                    </span>
                    <span>{size(o.size)}</span>
                  </label>
                ))}
              </div>
              {!candidates.length && !catalog.partial && inst.loader !== 'vanilla' && (
                <div className="optNotice">
                  <CircleCheck />
                  当前没有需要补装的匹配项目
                </div>
              )}
              {candidates.length > 0 && (
                <p className="optNote">来自 Modrinth · 自动补齐必需前置，仅将新模组加入当前预设。</p>
              )}
              {catalog.notes.map((n) => (
                <p className="optNote" key={n}>
                  {n}
                </p>
              ))}
            </>
          )}
          <div className="row sectionTitle">
            <h3>
              已安装<small>{installed.length}</small>
            </h3>
            <button className="link" onClick={() => go('mods')}>
              管理模组
              <ChevronRight />
            </button>
          </div>
          <div className="optList">
            {installed.map((o) => (
              <div className="optRow" key={o.file + o.id} title={o.file}>
                {mark(o)}
                {title(o)}
                <span className="optVersion" title={o.version}>
                  {o.version || '版本未知'}
                </span>
                <span className={'optState ' + (o.enabled ? 'mint' : '')}>
                  {o.enabled ? <CircleCheck /> : <Minus />}
                  {o.inferred ? '文件名推测' : o.enabled ? '已启用' : '已停用'}
                </span>
              </div>
            ))}
          </div>
          {!installed.length && <div className="optNotice">当前实例尚未识别到已知的优化模组。</div>}
          <p className="optNote">启用状态来自当前预设中的文件，实际加载结果以游戏日志为准。</p>
        </>
      )}
    </div>
  )
}

function Mods({
  inst,
  app,
  edit,
  rev,
  dictionary,
  call,
  go,
  pick,
  show,
  folder,
  preset,
  message,
  busy,
  source,
}) {
  const [data, set] = useState(null),
    [q, query] = useState(''),
    [group, filter] = useState(''),
    [status, choose] = useState(''),
    [modal, open] = useState(null),
    [name, input] = useState(''),
    [checked, check] = useState([]),
    [loading, load] = useState(true)
  const get = async () => {
    load(true)
    const v = await call('mods', { key: inst.key })
    set(v)
    load(false)
  }
  useEffect(() => {
    get()
  }, [rev, dictionary?.revision])
  const close = () => open(null)
  const form = (type, value = '') => {
    input(value)
    open({ type })
  }
  if (!data)
    return loading ? (
      <Wait text="正在读取模组及内嵌前置…" />
    ) : (
      <Empty text="读取失败">
        <button onClick={get}>重试</button>
      </Empty>
    )
  const list = data.items,
    active = data.active,
    presets = data.presets
  const groups = Array.from(new Set(list.map((i) => i.category))).sort()
  const filtered = list.filter(
    (i) =>
      (!group || i.category === group) &&
      (!status ||
        (status === 'missing' ? i.enabled && i.missing.length : status === 'on' ? i.enabled : !i.enabled)) &&
      [i.name, i.zh, i.aliases, i.file, ...i.ids].join(' ').toLowerCase().includes(q.toLowerCase()),
  )
  const change = async (action, files = [], enabled = false, value = name) => {
    if (busy) return message('请等待当前任务完成', true)
    const result = await edit({ action, files, enabled, name: value })
    if (result) {
      set(result)
      close()
      check([])
    }
  }
  const row = modal?.item
  const titles = {
    copy: '复制当前预设',
    empty: '新建空白预设',
    rename: '重命名预设',
    category: '设置模组分类',
    sets: '管理预设',
    remove: '移出模组',
    detail: '模组详情',
    confirm: '删除预设',
  }
  const all = filtered.length > 0 && filtered.every((i) => checked.includes(i.file))
  const miss = list.filter((i) => i.enabled && i.missing.length).length
  return (
    <>
      <div className="row presetBar">
        <div className="actions">
          <Layers3 className="mint" />
          <Select title="当前预设" value={active} onChange={preset}>
            {presets.map((p) => (
              <option key={p.name}>{p.name}</option>
            ))}
          </Select>
          <Icon title="管理预设" icon={SlidersHorizontal} onClick={() => form('sets')} />
          <Icon title="复制当前预设" icon={Copy} onClick={() => form('copy', active + ' ' + t('副本'))} />
        </div>
        <div className="actions">
          <Icon icon={FolderOpen} title="模组目录" onClick={() => folder('mods')} />
          <button onClick={() => pick('jar')}>
            <Import />
            本地导入
          </button>
          <button className="primary" onClick={() => go('mod')}>
            <Plus />
            下载模组
          </button>
        </div>
      </div>
      <div className="filters">
        <SearchBar placeholder="搜索模组、文件名或 ID" value={q} onChange={query} />
        <Select value={group} onChange={filter}>
          <option value="">全部分类</option>
          {groups.map((g) => (
            <option key={g}>{g}</option>
          ))}
        </Select>
        <Select value={status} onChange={choose}>
          <option value="">全部状态 ({list.length})</option>
          <option value="on">已启用 ({inst.enabled})</option>
          <option value="off">已停用 ({inst.count - inst.enabled})</option>
          <option value="missing">待核对前置 ({miss})</option>
        </Select>
        <Icon title="重新扫描" icon={RefreshCw} onClick={get} />
      </div>
      <div className="row bulk">
        <label>
          <input
            type="checkbox"
            checked={all}
            onChange={() => check(all ? [] : filtered.map((i) => i.file))}
          />
          {checked.length ? '已选 ' + checked.length + ' 项' : '共 ' + filtered.length + ' 个模组'}
        </label>
        {checked.length > 0 ? (
          <div className="actions">
            <button
              onClick={() =>
                show({
                  type: 'detail',
                  kind: 'mod',
                  source: 'curseforge',
                  repair: [...checked],
                  hit: { name: '已选 ' + checked.length + ' 个模组 · CurseForge' },
                })
              }
            >
              <Link2 />
              补齐前置
            </button>
            <button onClick={() => change('toggle', checked, true)}>启用</button>
            <button onClick={() => change('toggle', checked)}>停用</button>
            <button onClick={() => form('category')}>
              <Tags />
              分类
            </button>
            <button onClick={() => check([])}>取消</button>
          </div>
        ) : (
          <span>
            {inst.mc} · {loaders[inst.loader]} {inst.build}
          </span>
        )}
      </div>
      <div className="modList">
        {filtered.map((i) => (
          <div className="modRow" key={i.file}>
            <input
              type="checkbox"
              aria-label={'选择 ' + i.name}
              checked={checked.includes(i.file)}
              onChange={(e) =>
                check(e.target.checked ? [...checked, i.file] : checked.filter((k) => k !== i.file))
              }
            />
            <button
              className={'modTitle ' + (i.enabled ? '' : 'dim')}
              onClick={() => open({ type: 'detail', item: i })}
            >
              <Picture url={i.icon} fallback={Blocks} />
              <div className="left">
                <b title={i.name}>
                  {app.config.modNames === 'file'
                    ? i.file
                    : !isEnglish() && app.config.modNames === 'chinese' && i.zh
                      ? i.zh + ' · ' + i.name
                      : i.name}
                </b>
                <p title={i.file}>
                  {app.config.modNames === 'file'
                    ? (!isEnglish() && i.zh) || i.name
                    : app.config.modNames === 'original'
                      ? i.version || i.file
                      : i.file}
                </p>
              </div>
            </button>
            {i.enabled && i.missing.length > 0 && (
              <Icon
                className="warning"
                icon={TriangleAlert}
                title={'待核对前置 · ' + i.missing.join(', ')}
                onClick={() => open({ type: 'detail', item: i })}
              />
            )}
            <button
              className="tag"
              onClick={() => {
                check([i.file])
                form('category', i.category)
              }}
            >
              {i.category}
            </button>
            <button
              role="switch"
              aria-checked={i.enabled}
              title={i.enabled ? '停用' : '启用'}
              className="toggle"
              onClick={() => change('toggle', [i.file], !i.enabled)}
            />
            <Icon
              icon={MoreHorizontal}
              title="详情与前置"
              onClick={() => open({ type: 'detail', item: i })}
            />
          </div>
        ))}
      </div>
      {!filtered.length && (
        <Empty text={list.length ? '没有符合条件的模组' : '这个实例还没有模组'}>
          <button onClick={() => go('mod')}>下载模组</button>
        </Empty>
      )}
      {modal && (
        <Modal title={titles[modal.type]} close={close}>
          {modal.type === 'sets' ? (
            <>
              <p>每个预设单独记录启用的文件，切换时同步到 mods 目录。</p>
              {presets.map((p) => (
                <div className="row presetItem" key={p.name}>
                  <b>
                    {p.name} · {p.count} 个
                  </b>
                  {p.name === active ? (
                    <Icon icon={Pencil} title="重命名" onClick={() => form('rename', active)} />
                  ) : (
                    <div className="actions">
                      <button onClick={() => change('switch', [], false, p.name)}>切换</button>
                      <Icon
                        icon={Trash2}
                        title="删除预设"
                        onClick={() => open({ type: 'confirm', name: p.name })}
                      />
                    </div>
                  )}
                </div>
              ))}
              <footer>
                <button onClick={() => form('empty')}>新建空白</button>
                <button className="primary" onClick={() => form('copy', active + ' ' + t('副本'))}>
                  复制当前预设
                </button>
              </footer>
            </>
          ) : modal.type === 'confirm' ? (
            <>
              <p>删除预设「{modal.name}」？模组文件将保留。</p>
              <footer>
                <button onClick={close}>取消</button>
                <button className="danger" onClick={() => change('delete', [], false, modal.name)}>
                  删除预设
                </button>
              </footer>
            </>
          ) : row ? (
            <>
              <div className="actions">
                <Picture url={row.icon} />
                <div>
                  <h3>
                    {!isEnglish() && row.zh ? row.zh + ' · ' : ''}
                    {row.name}
                  </h3>
                  <p>
                    {row.version} · {size(row.size)}
                  </p>
                </div>
              </div>
              <p className="path">{row.file}</p>
              {modal.type === 'remove' ? (
                <>
                  <p>这个模组将从所有预设中移出。原文件保存在实例的 Cottonap-Removed 文件夹，可手动导回。</p>
                  <footer>
                    <button onClick={close}>取消</button>
                    <button className="danger" onClick={() => change('remove', [row.file])}>
                      确认移出
                    </button>
                  </footer>
                </>
              ) : (
                <>
                  <p>模组 ID　{row.ids.join(', ') || '未识别'}</p>
                  <p>声明的必需前置　{row.requires.join(', ') || '未发现'}</p>
                  {row.missing.length > 0 && (
                    <p className="warning">未识别到 {row.missing.join(', ')}，可能由内嵌库提供。</p>
                  )}
                  <p>通过本地文件指纹匹配原版本，解析必需前置。可在下一步切换 Modrinth 和 CurseForge。</p>
                  <footer>
                    <button className="danger" onClick={() => open({ type: 'remove', item: row })}>
                      移出
                    </button>
                    <button
                      onClick={() => {
                        check([row.file])
                        form('category', row.category)
                      }}
                    >
                      分类
                    </button>
                    <button
                      className="primary"
                      onClick={() => {
                        close()
                        show({
                          type: 'detail',
                          repair: row.file,
                          hit: row,
                          kind: 'mod',
                          source: row.source.provider || source,
                        })
                      }}
                    >
                      <Link2 />
                      检查并补齐前置
                    </button>
                  </footer>
                </>
              )}
            </>
          ) : (
            <form
              onSubmit={(e) => {
                e.preventDefault()
                change(modal.type, modal.type === 'category' ? checked : [])
              }}
            >
              <input
                autoFocus
                required={modal.type !== 'category'}
                placeholder={modal.type === 'category' ? '输入分类，留空恢复自动识别' : '预设名称'}
                value={name}
                onChange={(e) => input(e.target.value)}
                list={modal.type === 'category' ? 'cats' : undefined}
              />
              <datalist id="cats">
                {groups.map((g) => (
                  <option key={g}>{g}</option>
                ))}
              </datalist>
              {modal.type === 'empty' && <p>创建并切换到空白预设，将停用所有模组。原预设会保留。</p>}
              <footer>
                <button type="button" onClick={close}>
                  取消
                </button>
                <button className="primary">确定</button>
              </footer>
            </form>
          )}
        </Modal>
      )}
    </>
  )
}
function SourceTabs({ source, onChange }) {
  return (
    <div className="sourceTabs" role="group" aria-label="下载源">
      <button aria-pressed={source === 'modrinth'} onClick={() => onChange('modrinth')}>
        <Globe />
        Modrinth
      </button>
      <button aria-pressed={source === 'curseforge'} onClick={() => onChange('curseforge')}>
        <Flame />
        CurseForge
      </button>
    </div>
  )
}
function CFConfig({ app, update, call, message, busy }) {
  const [secret, enter] = useState(''),
    [testing, test] = useState(false)
  const mode = app.curseforge
  const configure = async (clear = false) => {
    test(true)
    const next = await call('cf_configure', { value: clear ? '' : secret, clear })
    test(false)
    if (next) {
      enter('')
      update(next)
      message(clear ? '已清除本地密钥' : 'CurseForge 连接成功')
    }
  }
  return (
    <section className="card settings cfConfig">
      <div className="row">
        <h3>
          <Flame />
          CurseForge
        </h3>
        <span className="chip">{hasCF(app) ? '官方 API' : 'MCIM 公益镜像'}</span>
      </div>
      <p>
        {hasCF(app) ? '使用已配置的官方接口。' : '默认通过 MCIM 查询项目、版本和前置，无需申请密钥。'}
        补齐前置时仅提交所选文件的指纹。作者限制分发的文件需从官网下载。
      </p>
      <div className="actions cfLinks">
        <button className="link" onClick={() => call('folder', { type: 'cf_manual' })}>
          <FolderOpen />
          手动文件目录
        </button>
        {!hasCF(app) && (
          <button className="link" disabled={testing || busy} onClick={() => configure()}>
            <ShieldCheck />
            {testing ? '正在连接…' : '测试镜像'}
          </button>
        )}
      </div>
      <details open={mode === 'invalid' || undefined}>
        <summary>高级选项 · 直连官方 API</summary>
        <p>
          {
            {
              saved: '已启用 Windows 加密保存的密钥。',
              env: '已启用环境变量中的密钥。',
              invalid: '原密钥无法读取，已切换至 MCIM。',
              none: '仅供已有官方授权的开发者使用。',
            }[mode]
          }
        </p>
        <div className="actions">
          <input
            aria-label="CurseForge API 密钥"
            type="password"
            autoComplete="off"
            spellCheck="false"
            placeholder={
              ['saved', 'env'].includes(mode)
                ? '已配置，留空测试连接或输入新密钥'
                : '输入 CurseForge API 密钥'
            }
            value={secret}
            onChange={(e) => enter(e.target.value)}
          />
          <button disabled={testing || busy} onClick={() => configure()}>
            {testing ? <LoaderCircle className="spin" /> : <ShieldCheck />}
            {secret ? '验证并保存' : '测试连接'}
          </button>
        </div>
        <div className="actions cfLinks">
          <button className="link" onClick={() => call('cf_web', { action: 'help' })}>
            <ExternalLink />
            官方申请说明
          </button>
          {['saved', 'invalid'].includes(mode) && (
            <button className="link warning" disabled={testing || busy} onClick={() => configure(true)}>
              清除本地密钥
            </button>
          )}
        </div>
      </details>
    </section>
  )
}
const hasCF = (app) => app.config.communitySource !== 'mirror' && ['env', 'saved'].includes(app.curseforge)
function ManualFiles({ files, call }) {
  if (!files?.length) return null
  return (
    <section className="manual">
      <div className="row">
        <b>需手动下载 · {files.length}</b>
        <button onClick={() => call('folder', { type: 'cf_manual' })}>
          <FolderOpen />
          手动文件目录
        </button>
      </div>
      <p>请将官网文件按原名放入此目录，随后重新安装。棉眠会校验文件。</p>
      <div>
        {files.map((f) => (
          <button
            key={f.version}
            className="link"
            onClick={() => call('cf_web', { action: 'file', kind: f.kind, slug: f.slug, version: f.version })}
          >
            <ExternalLink />
            {f.name}
          </button>
        ))}
      </div>
    </section>
  )
}
function Market({ kind, inst, show, pick, app, source, setSource, call, dictionary }) {
  const pack = kind === 'modpack'
  const resource = resources.includes(kind)
  const cf = source === 'curseforge'
  const [cats, setCats] = useState([])
  const mod = kind === 'mod'
  const activeMC = inst?.mc || '1.21.1'
  const activeLoader = inst && inst.loader !== 'vanilla' ? inst.loader : ''
  const [versions, setVersions] = useState([
    '1.21.4',
    '1.21.1',
    '1.20.1',
    '1.19.2',
    '1.18.2',
    '1.16.5',
    '1.12.2',
  ])
  useEffect(() => {
    if (resource) return
    let active = true
    ask('releases')
      .then((rows) => {
        if (active && rows.length) setVersions(rows)
      })
      .catch(() => {})
    return () => {
      active = false
    }
  }, [resource])
  const [q, query] = useState(''),
    [category, filter] = useState(''),
    [order, sort] = useState('relevance'),
    [page, index] = useState(0),
    [loader, setLoader] = useState(mod ? activeLoader : ''),
    [mc, game] = useState(pack ? '' : activeMC)
  const [data, set] = useState(null),
    [error, fail] = useState(''),
    [attempt, retry] = useState(0)
  const change = (f) => (value) => {
    index(0)
    f(value)
  }
  useEffect(() => {
    if (!cf) return
    let valid = true
    ask('cf_categories', { kind })
      .then((list) => {
        if (valid) setCats(list)
      })
      .catch(() => {})
    return () => {
      valid = false
    }
  }, [cf, kind])
  useEffect(() => {
    let valid = true
    set(null)
    fail('')
    const id = setTimeout(
      () =>
        ask('search', { source, kind, query: q, mc, loader, category, order, offset: page * 18 })
          .then((data) => {
            if (valid) set(data)
          })
          .catch((e) => {
            if (valid) fail(e.message)
          }),
      cf ? 450 : 300,
    )
    return () => {
      valid = false
      clearTimeout(id)
    }
  }, [source, q, category, order, page, mc, loader, attempt, dictionary?.revision])
  const changed = mod && (mc !== activeMC || loader !== activeLoader)
  const choices = [
    ...new Set([...versions, activeMC, ...app.instances.map((i) => i.mc), ...(mod ? [mc] : [])]),
  ]
  return (
    <>
      <div className="row marketHead">
        <div className="actions">
          {kind === 'world' ? (
            <b>CurseForge</b>
          ) : (
            <SourceTabs
              source={source}
              onChange={(s) => {
                if (s !== source) {
                  filter('')
                  index(0)
                  set(null)
                  setSource(s)
                }
              }}
            />
          )}
          <em />
          {cf && !hasCF(app) && <span className="chip">MCIM 镜像</span>}
          {pack
            ? '安装到新的独立实例'
            : resource
              ? t(nav[kind][1]) + ' · ' + inst.mc
              : !inst
                ? t('尚未选择实例')
                : t('当前实例') + ' · ' + inst.mc + ' ' + t(loaders[inst.loader])}
        </div>
        {changed && inst && (
          <button
            className="followGame"
            onClick={() => {
              game(activeMC)
              setLoader(activeLoader)
              index(0)
            }}
          >
            <RefreshCw />
            跟随当前实例
          </button>
        )}
        {resource && kind !== 'datapack' && (
          <button onClick={() => call('folder', { type: kind, key: inst.key })}>
            <FolderOpen />
            打开文件夹
          </button>
        )}
        {pack && (
          <button onClick={() => pick(cf ? 'cfpack' : 'pack')}>
            <Import />
            {cf ? '导入 .zip' : '导入 .mrpack'}
          </button>
        )}
      </div>
      <div className={mod ? 'filters modFilters' : 'filters'}>
        <SearchBar
          value={q}
          onChange={change(query)}
          placeholder={
            resource
              ? '搜索资源名称'
              : cf
                ? pack
                  ? '搜索整合包名称、ID 或链接'
                  : '搜索中文名、英文名、ID 或链接'
                : pack
                  ? '搜索整合包，如 All the Mods'
                  : '搜索模组，如 机械动力、钠、Iris'
          }
        />
        {(mod || pack) && (
          <>
            {mod ? (
              <Select title="游戏版本" className="filterVersion" value={mc} onChange={change(game)}>
                {choices.map((v) => (
                  <option key={v} value={v}>
                    {v}
                  </option>
                ))}
              </Select>
            ) : (
              <>
                <input
                  className="short"
                  list="packVersions"
                  placeholder="游戏版本"
                  value={mc}
                  onChange={(e) => change(game)(e.target.value)}
                />
                <datalist id="packVersions">
                  {choices.map((v) => (
                    <option key={v} value={v} />
                  ))}
                </datalist>
              </>
            )}
            <Select title="模组加载器" className="filterLoader" value={loader} onChange={change(setLoader)}>
              <option value="">{mod ? '全部加载器' : '加载器'}</option>
              {Object.keys(loaders)
                .filter((k) => k !== 'vanilla')
                .map((k) => (
                  <option key={k} value={k}>
                    {loaders[k]}
                  </option>
                ))}
            </Select>
          </>
        )}
        {(!resource || cf) && (
          <Select className="catSelect" value={category} onChange={change(filter)}>
            <option value="">全部分类</option>
            {cf
              ? cats.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))
              : (pack ? packcats : Object.keys(cat).slice(0, 14)).map((c) => (
                  <option key={c} value={c}>
                    {cat[c]}
                  </option>
                ))}
          </Select>
        )}
        <Select value={order} onChange={change(sort)}>
          <option value="relevance">综合排序</option>
          <option value="downloads">下载最多</option>
          <option value="updated">最近更新</option>
          <option value="newest">最新发布</option>
        </Select>
      </div>
      {cf && pack && loader && !mc && <p className="cfNote">输入游戏版本即可按加载器筛选搜索结果。</p>}
      {!data ? (
        error ? (
          <Empty icon={CircleAlert} text={error}>
            <div className="actions">
              <button onClick={() => retry(attempt + 1)}>重试</button>
              {cf && (
                <button onClick={() => call('cf_web', { action: 'search', kind, query: q })}>
                  <ExternalLink />
                  官网搜索
                </button>
              )}
            </div>
          </Empty>
        ) : (
          <Wait text={cf ? '正在查询 CurseForge…' : '正在查询 Modrinth…'} />
        )
      ) : data.hits.length ? (
        <>
          {data.keyword && <p className="matches">中文匹配 · {data.keyword}</p>}
          <div className="cards">
            {data.hits.map((h) => (
              <button
                className="project"
                key={h.id}
                onClick={() =>
                  show({ type: resource ? 'resource' : 'detail', kind, hit: h, loader, mc, source })
                }
              >
                <div className="cardTitle">
                  <Picture url={h.icon} fallback={pack ? PackageOpen : Box} />
                  <div className="left">
                    <b title={h.name}>
                      {!isEnglish() && h.zh ? h.zh + ' · ' : ''}
                      {h.name}
                    </b>
                    <p>{h.author}</p>
                  </div>
                  <ArrowUpRight />
                </div>
                <p className="desc" title={h.original || h.desc}>
                  {h.desc}
                </p>
                <div className="row">
                  <div className="actions">
                    {h.categories
                      .map((c) => (cf || resource ? c : cat[c]))
                      .filter(Boolean)
                      .slice(0, 2)
                      .map((c) => (
                        <span key={c} className="chip">
                          {c}
                        </span>
                      ))}
                  </div>
                  <span className="number">
                    {h.restricted ? '官网文件' : <Download />}
                    {count(h.downloads)}
                  </span>
                </div>
              </button>
            ))}
          </div>
          <footer className="pager">
            <Icon title="上一页" disabled={!page} icon={ArrowLeft} onClick={() => index(page - 1)} />
            {page + 1} / {Math.ceil(data.total / 18)}
            <Icon
              title="下一页"
              icon={ArrowRight}
              disabled={(page + 1) * 18 >= data.total}
              onClick={() => index(page + 1)}
            />
          </footer>
        </>
      ) : (
        <Empty text="未找到匹配项目，试试其他名称或筛选条件" />
      )}
    </>
  )
}
function SkinView({ src, variant }) {
  const ref = useRef(null),
    [back, rotate] = useState(false)
  useEffect(() => {
    if (!src) return
    const im = new Image(),
      canvas = ref.current
    let alive = true
    im.onload = () => {
      if (!alive) return
      const g = canvas.getContext('2d')
      const arm = variant === 'slim' ? 3 : 4,
        modern = im.height === 64
      g.imageSmoothingEnabled = false
      g.clearRect(0, 0, 16, 32)
      const part = (sx, sy, w, h, x, y, d, mirror = false) => {
        g.save()
        if (mirror) {
          g.translate(2 * x + w, 0)
          g.scale(-1, 1)
        }
        g.drawImage(im, sx + (back ? w + d : 0), sy, w, h, x, y, w, h)
        g.restore()
      }
      const limb = (right, left, w, h, y, x) => {
        const opposite = 16 - x - w
        part(...right, w, h, back ? opposite : x, y, 4)
        part(...(modern ? left : right), w, h, back ? x : opposite, y, 4, !modern)
      }
      part(8, 8, 8, 8, 4, 0, 8)
      part(40, 8, 8, 8, 4, 0, 8)
      part(20, 20, 8, 12, 4, 8, 4)
      limb([44, 20], [36, 52], arm, 12, 8, 4 - arm)
      limb([4, 20], [20, 52], 4, 12, 20, 4)
      if (modern) {
        part(20, 36, 8, 12, 4, 8, 4)
        limb([44, 36], [52, 52], arm, 12, 8, 4 - arm)
        limb([4, 36], [4, 52], 4, 12, 20, 4)
      }
    }
    im.src = src
    return () => {
      alive = false
    }
  }, [src, variant, back])
  return (
    <div className="skinView">
      {src ? (
        <canvas width="16" height="32" ref={ref} aria-label="皮肤预览" />
      ) : (
        <div className="skinEmpty">
          <Shirt />
          <b>皮肤预览</b>
          <p>PNG · 64 × 64 / 64 × 32</p>
        </div>
      )}
      {src && (
        <button onClick={() => rotate(!back)}>
          <RotateCw />
          {back ? '查看正面' : '查看背面'}
        </button>
      )}
    </div>
  )
}
const flagTitles = {
  DisableSelfModel: '显示自己的模型',
  DisableOtherModel: '显示其他玩家的模型',
  DisableSelfHands: '显示第一人称手臂',
  UseCompatibilityRenderer: '兼容渲染模式',
  DisablePlayerRender: '显示纸娃娃',
}
function Appearance({ inst, app, call, settings, show, go, folder, busy, message, rev }) {
  const [tab, select] = useState('原版皮肤'),
    [data, set] = useState(null),
    [err, fail] = useState(''),
    [version, reload] = useState(0)
  const [fromFile, fileSelected] = useState(false),
    [png, preview] = useState(''),
    [variant, model] = useState('classic'),
    [flags, change] = useState({}),
    [confirm, askConfirm] = useState(''),
    [working, lock] = useState(false)
  useEffect(() => {
    let alive = true
    ask('appearance', { key: inst.key })
      .then((d) => {
        if (alive) {
          set(d)
          change(d.flags)
          fail('')
        }
      })
      .catch((e) => {
        if (alive) fail(e.message)
      })
    return () => {
      alive = false
    }
  }, [inst.key, rev, version])
  if (err)
    return (
      <Empty text={err}>
        <button onClick={() => reload((v) => v + 1)}>重试</button>
      </Empty>
    )
  if (!data) return <Wait />
  const link = (page) => call('appearance_link', { page })
  const apply = async (options) => {
    lock(true)
    const r = await call('appearance_apply', { key: inst.key, player: data.player, ...options })
    lock(false)
    if (r) {
      message('外观设置已保存')
      reload((v) => v + 1)
    }
  }
  const choose = async (kind) => {
    lock(true)
    const r = await call(kind === 'sample' ? 'sample_skin' : 'pick', { kind, key: inst.key })
    lock(false)
    if (!r) return
    if (kind === 'skin' || kind === 'sample') {
      if (kind === 'sample') model('classic')
      preview(r)
      fileSelected(true)
    } else {
      message('模型已导入')
      reload((v) => v + 1)
    }
  }
  const cloud = async (action) => {
    askConfirm('')
    lock(true)
    const res = await call('skin_profile', {
      action,
      player: data.player,
      variant,
      confirm: action !== 'preview',
    })
    lock(false)
    if (!res) return
    if (action === 'preview') {
      fileSelected(false)
      model(res.variant)
      preview(res.preview)
    } else {
      message('正版皮肤已更新')
      if (action === 'reset') {
        preview('')
        fileSelected(false)
      }
    }
  }
  const priority = (source) =>
    apply({
      action: 'priority',
      source,
      selected: source === 'LocalSkin' && !!png,
      model: variant === 'slim' ? 'slim' : 'default',
    })
  const integration = (id) => {
    const ysm = id === 'ysm',
      name = ysm ? 'Yes Steve Model' : 'CustomSkinLoader'
    const state = data[id],
      enabled = state === 'enabled'
    const install = () =>
      show({
        type: 'detail',
        kind: 'mod',
        mc: inst.mc,
        loader: inst.loader,
        source: 'modrinth',
        hit: { id: ysm ? '86xjpqqS' : 'idMHQ4n2', name, slug: ysm ? 'yes-steve-model' : 'customskinloader' },
      })
    return (
      <div className="modState row wrap">
        <div className="actions">
          <b>{name}</b>
          <span className={'chip ' + (enabled ? 'green' : '')}>
            {enabled ? '已启用' : state === 'disabled' ? '已停用' : '未安装'}
          </span>
        </div>
        {state === 'missing' ? (
          inst.loader === 'vanilla' ? (
            <button onClick={() => show({ type: 'new', version: inst.mc })}>新建模组实例</button>
          ) : (
            <button onClick={install}>
              <Download />
              安装模组
            </button>
          )
        ) : (
          <button onClick={() => go('mods')}>模组管理</button>
        )}
      </div>
    )
  }
  const disabled = busy || working
  return (
    <>
      <div className="row wrap appearanceTop">
        <div className="settingsTabs">
          {['原版皮肤', 'LittleSkin', 'YSM'].map((v) => (
            <button key={v} aria-pressed={tab === v} onClick={() => select(v)}>
              {v}
            </button>
          ))}
        </div>
        <div className="actions">
          <UserRound />
          {data.player}
          <Icon icon={RefreshCw} title="刷新" onClick={() => reload((v) => v + 1)} />
        </div>
      </div>
      {data.errors.map((e) => (
        <p key={e} className="warning">
          {e}
        </p>
      ))}
      {tab === '原版皮肤' ? (
        <div className="skinGrid">
          <div className="skinStage">
            <SkinView src={png || data.preview || sampleSkin} variant={variant} />
            <button onClick={() => choose('sample')} disabled={disabled}>
              <Heart />
              选择棉棉皮肤
            </button>
          </div>
          <div>
            <section className="card settings">
              <div className="row wrap">
                <h3>
                  <Shirt />
                  原版皮肤
                </h3>
                <button className="primary" onClick={() => choose('skin')} disabled={disabled}>
                  <Import />
                  选择 PNG
                </button>
              </div>
              <label>
                手臂类型
                <Select value={variant} onChange={model}>
                  <option value="classic">标准 · 4 px</option>
                  <option value="slim">纤细 · 3 px</option>
                </Select>
              </label>
              {app.account ? (
                <div className="actions wrap">
                  <button disabled={disabled} onClick={() => cloud('preview')}>
                    读取账号皮肤
                  </button>
                  <button disabled={disabled || !fromFile} onClick={() => askConfirm('upload')}>
                    上传到正版账号
                  </button>
                  <button disabled={disabled} onClick={() => askConfirm('reset')}>
                    恢复默认皮肤
                  </button>
                </div>
              ) : (
                <>
                  <p>登录 Microsoft 后可以更换正版皮肤。离线游戏可使用下方的本地皮肤。</p>
                  <div className="actions wrap">
                    <button onClick={() => settings('账号与环境')}>账号与环境</button>
                    <button onClick={() => link('vanilla')}>
                      <ExternalLink />
                      官网换肤
                    </button>
                  </div>
                </>
              )}
            </section>
            <section className="card settings">
              <h3>
                <SquareUser />
                本地皮肤
              </h3>
              {integration('csl')}
              <p>仅对当前实例生效，需要启用 CustomSkinLoader。会备份原配置及同名皮肤。</p>
              <div className="actions wrap">
                <button
                  disabled={disabled || !fromFile || data.csl !== 'enabled'}
                  onClick={() => priority('LocalSkin')}
                >
                  应用本地皮肤
                </button>
                <button disabled={disabled || data.csl !== 'enabled'} onClick={() => priority('Mojang')}>
                  正版优先
                </button>
              </div>
            </section>
          </div>
        </div>
      ) : tab === 'LittleSkin' ? (
        <section className="card settings">
          <h3>
            <Globe />
            LittleSkin
          </h3>
          {integration('csl')}
          <p>在 LittleSkin 为同名角色设置皮肤和披风，再将 LittleSkin 设为首选来源。不会更改登录身份。</p>
          <div className="row skinSource">
            <span>当前首选来源</span>
            <b>{data.priority || '模组默认'}</b>
          </div>
          <div className="actions wrap">
            <button
              className="primary"
              disabled={disabled || data.csl !== 'enabled'}
              onClick={() => priority('LittleSkin')}
            >
              LittleSkin 优先
            </button>
            <button disabled={disabled || data.csl !== 'enabled'} onClick={() => priority('Mojang')}>
              正版优先
            </button>
            <button onClick={() => link('littleskin')}>
              <ExternalLink />
              管理角色
            </button>
            <button onClick={() => folder('csl')}>
              <FolderOpen />
              配置目录
            </button>
            <button className="link" onClick={() => link('help')}>
              使用说明
            </button>
          </div>
          <p>保存时备份原配置，重新启动游戏后生效。</p>
        </section>
      ) : (
        <>
          <section className="card settings">
            {integration('ysm')}
            <p>
              模型按实例存放。进入游戏后按 {inst.loader === 'fabric' ? 'Y' : 'Alt + Y'}{' '}
              选择模型。多人服务器由服主管理模型。
            </p>
            <div className="actions wrap">
              <button className="primary" disabled={disabled} onClick={() => choose('ysm')}>
                <Import />
                导入模型
              </button>
              <button onClick={() => folder('ysm')}>
                <FolderOpen />
                模型文件夹
              </button>
              <button className="link" onClick={() => link('ysm')}>
                使用说明
              </button>
            </div>
            <div className="modelList">
              {data.models.length ? (
                data.models.map((n) => (
                  <div key={n}>
                    <Box />
                    {n}
                  </div>
                ))
              ) : (
                <p>还没有本地模型</p>
              )}
            </div>
          </section>
          <section className="card settings">
            <h3>
              <SlidersHorizontal />
              模型显示
            </h3>
            {Object.keys(flags).length ? (
              <>
                <p>{data.config}</p>
                {Object.entries(flags).map(([k, v]) => (
                  <Toggle
                    key={k}
                    label={flagTitles[k]}
                    value={k.startsWith('Disable') ? !v : v}
                    change={() => change({ ...flags, [k]: !v })}
                  />
                ))}
                <footer>
                  <button
                    className="primary"
                    disabled={disabled || JSON.stringify(flags) === JSON.stringify(data.flags)}
                    onClick={() => apply({ action: 'ysm', flags })}
                  >
                    保存模型设置
                  </button>
                </footer>
              </>
            ) : (
              <p>请先启动一次游戏以生成 YSM 配置</p>
            )}
          </section>
        </>
      )}
      {confirm && (
        <Modal close={() => askConfirm('')} title={confirm === 'upload' ? '上传到正版账号' : '恢复默认皮肤'}>
          <p>{data.player} · 此操作会更改账号的公开皮肤，所有实例都可能受到影响。</p>
          <footer>
            <button onClick={() => askConfirm('')}>取消</button>
            <button className="primary" onClick={() => cloud(confirm)}>
              确定
            </button>
          </footer>
        </Modal>
      )}
    </>
  )
}
function ResourceDetail({ kind, hit, inst, mc, source, close, call, task, busy }) {
  const [files, set] = useState(null),
    [version, pick] = useState(''),
    [worlds, saves] = useState([]),
    [world, select] = useState(''),
    [error, fail] = useState('')
  const cf = source === 'curseforge',
    data = kind === 'datapack'
  useEffect(() => {
    let alive = true
    Promise.all([
      ask('versions', { source, project: hit.id, kind, mc, loader: '' }),
      data ? ask('worlds', { key: inst.key }) : [],
    ])
      .then(([rows, names]) => {
        if (!alive) return
        set(rows)
        saves(names)
        pick((rows.find((r) => r.type === 'release') || rows[0])?.id || '')
      })
      .catch((e) => {
        if (alive) fail(e.message)
      })
    return () => {
      alive = false
    }
  }, [source, hit.id, inst.key, kind, mc])
  const info = {
    world: '解压到 saves 的新目录，不覆盖已有存档。',
    shader: '保存到 shaderpacks，请在游戏中使用兼容的光影加载器启用。',
    datapack: '安装到所选存档的 datapacks 目录。请先备份存档。',
    resourcepack: '保存到 resourcepacks，请在游戏内启用。',
  }
  return (
    <Modal title={nav[kind][1]} close={close} wide>
      <div className="cardTitle">
        <Picture url={hit.icon} />
        <div className="left">
          <h3>{hit.name}</h3>
          <p>
            {inst.name} · {mc}
          </p>
        </div>
        <Icon
          title="在浏览器打开项目"
          icon={ExternalLink}
          onClick={() => call(cf ? 'cf_web' : 'website', { action: 'project', kind, slug: hit.slug })}
        />
      </div>
      <p>{hit.desc}</p>
      {error ? (
        <p className="warning">{error}</p>
      ) : files === null ? (
        <Wait />
      ) : !files.length ? (
        <p>没有与当前版本匹配的 ZIP 文件</p>
      ) : (
        <>
          <label>
            选择版本
            <Select value={version} onChange={pick}>
              {files.map((f) => (
                <option key={f.id} value={f.id}>
                  {f.name} · {size(f.size)} · {f.date}
                </option>
              ))}
            </Select>
          </label>
          {data && (
            <label>
              目标存档
              <Select value={world} onChange={select}>
                <option value="">{worlds.length ? '请选择存档' : '请先在游戏中创建存档'}</option>
                {worlds.map((n) => (
                  <option translate="no" key={n} value={n}>
                    {n}
                  </option>
                ))}
              </Select>
            </label>
          )}
          <p>{info[kind]}</p>
        </>
      )}
      <footer>
        <button onClick={close}>取消</button>
        {cf && version && (
          <button onClick={() => call('cf_web', { action: 'file', kind, slug: hit.slug, version })}>
            官网下载
          </button>
        )}
        <button
          className="primary"
          disabled={busy || !version || (data && !world)}
          onClick={() => task('install_resource', { kind, source, project: hit.id, version, world })}
        >
          <Download />
          下载并安装
        </button>
      </footer>
    </Modal>
  )
}

function Toggle({ label, value, change, disabled = false }) {
  return (
    <div className="row settingToggle">
      <span>{label}</span>
      <button
        className="toggle"
        role="switch"
        aria-label={label}
        aria-checked={value}
        disabled={disabled}
        onClick={() => change(!value)}
      />
    </div>
  )
}

function UpdateSettings({ updates: u, setUpdates, app, call, form, patch, task, busy }) {
  const checking = u.status === 'checking'
  return (
    <>
      <section className="card settings">
        <h3>
          <Languages />
          语言 / Language
        </h3>
        <div className="sourceTabs" role="group" aria-label="语言 / Language">
          {['zh', 'en'].map((l) => (
            <button key={l} aria-pressed={form.language === l} onClick={() => patch('language')(l)}>
              {l === 'zh' ? '简体中文' : 'English'}
            </button>
          ))}
        </div>
      </section>
      <section className="card settings">
        <div className="row">
          <h3>
            <CloudDownload />
            启动器更新
          </h3>
          <b>Cottonap v{app.version}</b>
        </div>
        <p>GitHub · iLrs9935/Cottonap</p>
        <Toggle label="启动时自动检查更新" value={form.autoUpdate} change={patch('autoUpdate')} />
        <label>
          GitHub 下载源
          <Select value={form.githubSource} onChange={patch('githubSource')}>
            <option value="auto">自动 · GitHub 优先，失败切换镜像</option>
            <option value="mirror">镜像优先 · gh-proxy.com</option>
            <option value="official">仅 GitHub 官方源</option>
          </Select>
        </label>
        <p>只检测稳定版，下载后核对 GitHub 提供的 SHA-256。不会自动运行或覆盖当前程序。</p>
        <div className="row wrap">
          <b>
            {checking
              ? '正在检查更新…'
              : u.status === 'failed'
                ? '检查失败，请稍后重试'
                : u.newer
                  ? '有新版本'
                  : u.latest
                    ? '已是最新版本'
                    : '尚未检查'}{' '}
            {u.latest || ''}
          </b>
          <div className="actions wrap">
            <button onClick={() => call('release_page')}>
              <ExternalLink />
              发布页
            </button>
            <button onClick={() => call('folder', { type: 'updates' })}>
              <FolderOpen />
              更新目录
            </button>
            <button
              disabled={checking || app.config.githubSource !== form.githubSource}
              onClick={async () => {
                const v = await call('check_update')
                if (v) setUpdates(v)
              }}
            >
              <RefreshCw className={checking ? 'spin' : ''} />
              检查更新
            </button>
            {u.newer && u.asset && (
              <button className="primary" disabled={busy || checking} onClick={() => task('download_update')}>
                <Download />
                下载更新
              </button>
            )}
          </div>
        </div>
        {form.githubSource !== app.config.githubSource ? (
          <p>保存后使用新来源</p>
        ) : (
          u.checked && (
            <p>
              {u.checked} · {u.via === 'mirror' ? 'gh-proxy.com' : 'GitHub'}
            </p>
          )
        )}
      </section>
    </>
  )
}

function Detail({
  hit,
  kind,
  mc,
  loader,
  inst,
  app,
  show,
  select,
  call,
  task,
  busy,
  repair,
  close,
  source: initial,
  preferred,
  pageLimit,
}) {
  const [source, switchTo] = useState(initial || 'modrinth'),
    [limit, more] = useState(pageLimit || 100),
    [retry, recheck] = useState(0)
  const cf = source === 'curseforge'
  const [versions, set] = useState([]),
    [ver, choose] = useState(''),
    [plan, resolve] = useState(null),
    [error, fail] = useState(''),
    [loading, load] = useState(true)
  const pack = kind === 'modpack'
  useEffect(() => {
    if (repair) return
    let valid = true
    ask('versions', { source, project: hit.id, kind, mc, loader, ...(cf ? { count: limit } : {}) })
      .then((rows) => {
        if (!valid) return
        set(rows)
        if (rows.length)
          choose(
            (prev) =>
              rows.find((r) => r.id === (prev || preferred))?.id ||
              (rows.find((r) => r.type === 'release') || rows[0]).id,
          )
        else fail('没有与当前版本和加载器匹配的文件')
      })
      .catch((e) => {
        if (valid) fail(e.message)
      })
      .finally(() => {
        if (valid) load(false)
      })
    return () => {
      valid = false
    }
  }, [limit])
  const selected = versions.find((v) => v.id === ver)
  const accepts = (i) =>
    i &&
    i.loader !== 'vanilla' &&
    selected?.mc?.includes(i.mc) &&
    selected?.loaders?.includes(i.loader) &&
    (!loader || i.loader === loader) &&
    (!mc || i.mc === mc)
  const mismatch = !!(!repair && !pack && selected && !accepts(inst))
  const target = mismatch && app.instances.find(accepts)
  const suggestedLoader = loader || selected?.loaders?.find((k) => loaders[k] && k !== 'vanilla')
  useEffect(() => {
    if (pack || mismatch || (!repair && !ver)) return
    let valid = true
    fail('')
    resolve(null)
    load(true)
    ask('plan', { source, project: hit.id, slug: hit.slug, key: inst.key, version: ver, repair })
      .then((p) => {
        if (valid) resolve(p)
      })
      .catch((e) => {
        if (valid) fail(e.message)
      })
      .finally(() => {
        if (valid) load(false)
      })
    return () => {
      valid = false
    }
  }, [ver, source, retry, inst?.key, mismatch])
  const need = plan?.items.filter((i) => !i.enabled) || [],
    manual = need.filter((i) => i.manual).map((i) => i.manual)
  return (
    <Modal close={close} title={pack ? '安装整合包' : repair ? '补齐前置' : '安装模组'} wide>
      <div className="cardTitle">
        <Picture url={hit.icon} />
        <div className="left">
          <h3>
            {!isEnglish() && hit.zh ? hit.zh + ' · ' : ''}
            {hit.name}
          </h3>
          <p>
            {pack
              ? '新建独立实例'
              : inst
                ? inst.name + ' · ' + t(loaders[inst.loader]) + ' ' + inst.mc
                : '尚未选择实例'}
          </p>
        </div>
        {hit.slug && (
          <Icon
            title="在浏览器打开项目"
            icon={ExternalLink}
            onClick={() =>
              cf
                ? call('cf_web', { action: 'project', kind, slug: hit.slug })
                : call('website', { kind, slug: hit.slug })
            }
          />
        )}
      </div>
      {repair && !Array.isArray(repair) && (
        <div className="repairTabs">
          <SourceTabs
            source={source}
            onChange={(s) => {
              if (s !== source) {
                resolve(null)
                fail('')
                load(true)
                switchTo(s)
              }
            }}
          />
        </div>
      )}
      {hit.desc && <p title={hit.original}>{hit.desc}</p>}
      {!!versions.length && (
        <label>
          选择版本
          <Select
            value={ver}
            onChange={(v) => {
              resolve(null)
              choose(v)
            }}
          >
            {versions.map((v) => (
              <option key={v.id} value={v.id}>
                {v.name}　·　
                {pack || !loader
                  ? v.loaders.map((k) => loaders[k] || k).join('/') +
                    ' ' +
                    (mc || v.mc.slice(0, 2).join('/')) +
                    '　·　'
                  : ''}
                {v.type}　·　{v.date}
              </option>
            ))}
          </Select>
          {cf && versions.length === limit && limit < 10000 && (
            <button onClick={() => more(limit + 100)}>加载更早版本</button>
          )}
        </label>
      )}
      {mismatch ? (
        <div className="compatNote">
          <p>请选择与此文件匹配的游戏实例，再安装模组和前置。</p>
          <b>
            {mc} ·{' '}
            {loader
              ? loaders[loader]
              : selected.loaders.map((k) => loaders[k] || k).join(' / ') || t('未标注加载器')}
          </b>
          {target ? (
            <button className="primary" disabled={busy} onClick={() => select(target.key)}>
              切换到 <span translate="no">{target.name}</span>
            </button>
          ) : (
            suggestedLoader && (
              <button
                disabled={busy}
                className="primary"
                onClick={() =>
                  show({
                    type: 'new',
                    version: mc,
                    initialLoader: suggestedLoader,
                    resume: {
                      type: 'detail',
                      hit,
                      kind,
                      mc,
                      loader,
                      source,
                      preferred: ver,
                      pageLimit: limit,
                    },
                  })
                }
              >
                <Plus />
                新建匹配实例
              </button>
            )
          )}
        </div>
      ) : loading ? (
        <Wait text={versions.length || repair ? '正在递归解析必需前置…' : '正在读取版本…'} />
      ) : error ? (
        <p className="warning">{error}</p>
      ) : pack ? (
        <p>
          将下载整合包和客户端必需文件，并应用其配置。首次启动准备游戏环境。仅安装你信任的项目。
          {cf && '如有文件仅限官网下载，可在「下载任务」查看清单。'}
        </p>
      ) : (
        plan && (
          <>
            <div className="row planTitle">
              <b>安装清单 · {plan.items.length}</b>
              <span>共需下载 {size(need.reduce((s, x) => s + (x.present || x.local ? 0 : x.size), 0))}</span>
            </div>
            <div className="plan">
              {plan.items.map((i) => (
                <div className="row" key={i.file}>
                  <div className="left">
                    <b>
                      {i.root ? '主模组' : '前置'} · {i.name}
                    </b>
                    <p title={i.file}>{i.file}</p>
                    {i.previous.map((old) => (
                      <p key={old} className="warning" title={old}>
                        将停用 {old}
                      </p>
                    ))}
                  </div>
                  <span className={i.enabled ? 'mint' : ''}>
                    {i.enabled
                      ? '已启用'
                      : i.present
                        ? '重新启用'
                        : i.local
                          ? '手动文件已验证'
                          : i.manual
                            ? '需手动下载'
                            : size(i.size)}
                  </span>
                </div>
              ))}
            </div>
            <ManualFiles files={manual} call={call} />
            <p>只安装必需前置。若存在相同模组 ID 的旧版，将在当前预设中停用旧版，保留原文件。</p>
          </>
        )
      )}
      <footer>
        <button onClick={close}>关闭</button>
        {cf && !repair && selected && (
          <button onClick={() => call('cf_web', { action: 'file', kind, slug: hit.slug, version: ver })}>
            <ExternalLink />
            官网下载
          </button>
        )}
        {mismatch ? null : manual.length ? (
          <button className="primary" onClick={() => recheck(retry + 1)}>
            重新检查文件
          </button>
        ) : (
          <button
            className="primary"
            disabled={busy || loading || !!error || !(pack ? selected : need.length)}
            onClick={() =>
              pack
                ? task('install_pack', { source, project: hit.id, version: ver })
                : task('install', { token: plan.token })
            }
          >
            <Download />
            {pack ? '下载并安装' : plan && !need.length ? '已全部启用' : '一键安装'}
          </button>
        )}
      </footer>
    </Modal>
  )
}
function Jobs({ jobs, call, folder, inst }) {
  return (
    <>
      <div className="row marketHead">
        <p>本次会话中的任务</p>
        <button onClick={() => folder('data')}>
          <Folder />
          启动器目录
        </button>
      </div>
      {!jobs.length && <Empty icon={ArrowDownToLine} text="暂时没有任务" />}
      {jobs.map((j) => (
        <section className="card job" key={j.id}>
          <div className="row">
            <div className="actions">
              {j.status === 'running' ? (
                <LoaderCircle className="spin mint" />
              ) : j.status === 'done' ? (
                <CircleCheck className="mint" />
              ) : (
                <CircleAlert className="warning" />
              )}
              <b>{j.name}</b>
            </div>
            {j.status === 'running' ? (
              <button onClick={() => call('cancel')}>取消任务</button>
            ) : (
              <span>{j.time}</span>
            )}
          </div>
          <p className={j.status === 'error' ? 'warning' : ''}>{j.detail}</p>
          {j.optimizers?.length > 0 && <p>已启用的优化模组 · {j.optimizers.map((o) => o.name).join('、')}</p>}
          {j.shaderMemory && <ShaderReport info={j.shaderMemory} />}
          {j.vram && <VramReport info={j.vram} />}
          <ManualFiles files={j.manual} call={call} />
          {j.status === 'running' && <progress value={j.total ? j.n : undefined} max={j.total || 1} />}
        </section>
      ))}
      {inst && (
        <footer>
          <button onClick={() => folder('logs')}>
            <FileSearch />
            当前实例日志
          </button>
        </footer>
      )}
    </>
  )
}
function VramReport({ info }) {
  const card = info.stats
  return (
    <div className="shaderReport gpuReport">
      <span>显存 · {info.state}</span>
      {card && (
        <>
          <div>
            {card.name}
            {card.total > 0 &&
              card.used != null &&
              ' · 整卡专用显存 ' + card.used + ' / ' + card.total + ' MiB'}
          </div>
          <div>
            当前游戏 · 专用 {card.game ?? '—'} MiB · 共享 {card.shared ?? '—'} MiB
          </div>
        </>
      )}
      {info.skipNote && <div>{info.skipNote}</div>}
      {!card && info.state !== '游戏已退出' && info.state !== '已关闭' && <div>暂未获取游戏的显存读数</div>}
      {info.time && (
        <div>
          {info.time} · {info.reason} ·{' '}
          {info.count
            ? '已释放 ' + info.count + ' 个空闲缓冲区（' + (info.bytes / 1048576).toFixed(1) + ' MiB）'
            : '没有可释放的空闲缓冲区'}
        </div>
      )}
    </div>
  )
}

function ShaderReport({ info }) {
  return (
    <div className="shaderReport">
      <span>光影内存清理 · {info.state}</span>
      {info.count > 0 && (
        <div>
          已执行 {info.count} 次 · 最近 {info.time} · {info.reason}
          {info.heap?.length === 2 && (
            <b>
              Java 堆 {info.heap[0]} MB → {info.heap[1]} MB
            </b>
          )}
        </div>
      )}
      {info.skipped > 0 && (
        <div>
          {info.skipTime} · {info.skipNote}（共 {info.skipped} 次）
        </div>
      )}
      {info.error && <div className="warning">{info.error}</div>}
    </div>
  )
}

function MemorySettings({ inst, app, form, patch }) {
  const [current, setCurrent] = useState(null)
  useEffect(() => {
    if (!inst) return
    let valid = true
    const refresh = () =>
      ask('heap', { key: inst.key })
        .then((value) => {
          if (valid) setCurrent(value)
        })
        .catch(() => {})
    refresh()
    const id = setInterval(refresh, 6000)
    return () => {
      valid = false
      clearInterval(id)
    }
  }, [inst?.key])
  const heap = current || inst?.heap
  const auto = form.ramAuto
  const limit = Math.min(32768, Math.floor(app.memory / 512) * 512)
  const toggle = () => {
    if (auto && form.ram > limit) patch('ram')(limit)
    patch('ramAuto')(!auto)
  }
  return (
    <section className="card settings memoryCard">
      <div className="row">
        <h3>
          <MonitorCog />
          动态内存
        </h3>
        <div className="actions">
          自动分配
          <button
            className="toggle"
            role="switch"
            aria-label="自动分配内存"
            aria-checked={auto}
            onClick={toggle}
          />
        </div>
      </div>
      {heap && (
        <>
          <div className="row memoryNumbers">
            <b>
              {auto ? '预计上限' : '手动上限'} · {(auto ? heap.recommended : form.ram) / 1024} GB
            </b>
            <span>
              当前可用 {(heap.available / 1024).toFixed(1)} GB / 共 {Math.round(app.memory / 1024)} GB
            </span>
          </div>
          {auto && (
            <div className="heapBar">
              <i style={{ width: Math.min(100, (100 * heap.available) / app.memory) + '%' }} />
              <b style={{ width: Math.min(100, (100 * heap.recommended) / app.memory) + '%' }} />
            </div>
          )}
          <p>
            {inst.name} · Java {inst.java} · 已启用 {inst.enabled} 个模组
            {heap.pack > 0 && ' · 整合包建议 ' + heap.pack + ' MB'}
          </p>
        </>
      )}
      {!auto && (
        <>
          <label>最大内存 · {form.ram} MB</label>
          <input
            aria-label="最大内存"
            type="range"
            min="1024"
            max={limit}
            step="512"
            value={form.ram}
            onChange={(e) => patch('ram')(Number(e.target.value))}
          />
        </>
      )}
      <p>
        {auto
          ? '每次启动前按实例和可用内存重新计算。Java 按需扩展堆内存，为系统和图形渲染留出空间。'
          : '所有实例使用相同的上限，初始内存仍由启动器计算。'}
      </p>
      {auto && heap?.limited && (
        <p className="warning">当前内存紧张，建议关闭其他程序。此实例预计需要 {heap.target / 1024} GB。</p>
      )}
      {!auto && heap && form.ram > heap.available * 0.8 && (
        <p className="warning">设置值接近或超过当前可用内存，可能影响游戏稳定性。</p>
      )}
      <div className="row shaderToggle">
        <b>开启光影时自动清理内存</b>
        <button
          className="toggle"
          role="switch"
          aria-label="开启光影时自动清理内存"
          aria-checked={form.shaderCleanup}
          onClick={() => patch('shaderCleanup')(!form.shaderCleanup)}
        />
      </div>
      <p>光影加载稳定后检查 JVM 回收记录，刚完成回收时自动跳过。持续低内存时再检查。</p>
      <div className="row shaderToggle">
        <b>光影显存自动清理</b>
        <button
          className="toggle"
          role="switch"
          aria-label="光影显存自动清理"
          aria-checked={form.vramCleanup}
          onClick={() => patch('vramCleanup')(!form.vramCleanup)}
        />
      </div>
      <p>
        识别游戏使用的显卡。兼容的 Sodium
        会在光影加载后或显存紧张时释放空闲缓冲区，保留当前画质。其他环境仅监测。
      </p>
      <p>保存后从棉眠启动游戏，保持启动器运行或最小化。在「下载任务」查看清理结果。</p>
    </section>
  )
}
function NameDictionary({ info, form, patch, call, setDictionary }) {
  const [pending, setPending] = useState(false)
  const active = pending || info?.running
  const count = info?.counts || { mod: 0, modpack: 0 }
  const hasData = count.mod + count.modpack > 0
  const failed = info?.failed || []
  async function check() {
    setPending(true)
    try {
      const status = await call('dictionary_update')
      if (status) setDictionary(status)
    } finally {
      setPending(false)
    }
  }
  return (
    <div className="dictionary">
      <div className="row">
        <div>
          <b>中文词库</b>
          <span className="dictionaryCounts">
            {hasData
              ? count.mod.toLocaleString('zh-CN') +
                ' 个模组 · ' +
                count.modpack.toLocaleString('zh-CN') +
                ' 个整合包'
              : '内置常用词表'}
          </span>
        </div>
        <button disabled={active} onClick={check}>
          <RefreshCw className={active ? 'spin' : ''} />
          {active ? '正在检查…' : '立即更新'}
        </button>
      </div>
      <div className="dictionaryAuto">
        <button
          role="switch"
          className="toggle"
          aria-label="自动更新中文词库"
          aria-checked={form.autoDictionary}
          onClick={() => patch('autoDictionary')(!form.autoDictionary)}
        />
        <span>每天自动检查</span>
        <span>
          {active ? '正在同步 MC 百科数据' : info?.checked ? '最近同步 ' + info.checked : '尚未同步'}
        </span>
      </div>
      <p>来源为 MC 百科，由 PCL 和 HMCL 发布。已下载的词库可离线使用。</p>
      {!!failed.length && (
        <p className="warning">
          {failed.join('、')} 更新失败，{hasData ? '继续使用可用词库' : '暂用内置常用词表'}。
        </p>
      )}
    </div>
  )
}

function DownloadSettings({ form, patch, inst, call, dictionary, setDictionary }) {
  const source = (label, key) => (
    <label>
      {label}
      <Select title={label} value={form[key]} onChange={patch(key)}>
        <option value="auto">官方优先，失败时使用镜像</option>
        <option value="mirror">镜像优先，失败时使用官方源</option>
        <option value="official">仅使用官方源</option>
      </Select>
    </label>
  )
  const slider = (name, key, min, max, value) => (
    <label>
      {name}
      <span className="rangeRow">
        <input
          aria-label={name}
          type="range"
          min={min}
          max={max}
          value={form[key]}
          onChange={(e) => patch(key)(Number(e.target.value))}
        />
        <b>{value}</b>
      </span>
    </label>
  )
  return (
    <>
      <section className="card settings downloadPrefs">
        <h3>
          <CloudDownload />
          下载与镜像
        </h3>
        {source('文件下载源', 'fileSource')}
        {source('版本列表源', 'versionSource')}
        {slider('最大下载线程数', 'downloadThreads', 1, 16, form.downloadThreads + ' 个')}
        {slider('速度限制', 'speedLimit', 0, 100, form.speedLimit ? form.speedLimit + ' MiB/s' : '不限速')}
        <div className="row">
          <span>模组目标文件夹</span>
          {inst ? (
            <button className="link" onClick={() => call('folder', { type: 'mods', key: inst.key })}>
              <FolderOpen />
              {inst.name}
            </button>
          ) : (
            <span>尚未选择实例</span>
          )}
        </div>
        <p>
          游戏文件和版本列表使用 BMCLAPI 镜像，社区文件使用
          MCIM。限速与并发数适用于棉眠管理的文件下载，外部安装器自行管理网络。
        </p>
      </section>
      <section className="card settings downloadPrefs">
        <h3>
          <Globe />
          社区资源
        </h3>
        {source('社区资源来源', 'communitySource')}
        <NameDictionary info={dictionary} {...{ form, patch, call, setDictionary }} />
        <label>
          文件名格式
          <Select title="文件名格式" value={form.fileNames} onChange={patch('fileNames')}>
            <option value="original">保留原文件名</option>
            <option value="chinese">[机械动力] create-1.21.1.jar</option>
          </Select>
        </label>
        <label>
          模组管理样式
          <Select title="模组管理样式" value={form.modNames} onChange={patch('modNames')}>
            <option value="chinese">标题显示译名，详情显示文件名</option>
            <option value="original">标题显示原名，详情显示版本</option>
            <option value="file">标题显示文件名，详情显示译名</option>
          </Select>
        </label>
        <div className="row">
          <span>资源简介自动翻译为中文</span>
          <button
            role="switch"
            aria-label="资源简介自动翻译为中文"
            className="toggle"
            aria-checked={form.translate}
            onClick={() => patch('translate')(!form.translate)}
          />
        </div>
        <p>
          打开简介翻译后会向 MCIM
          查询公开项目的中文简介，缺少译文时显示原文。文件名格式仅应用于新安装的独立模组。
        </p>
        {form.communitySource === 'official' ? (
          <p className="warning">仅官方模式停用 MCIM 简介翻译，CurseForge 需要已配置的官方密钥。</p>
        ) : (
          <p>未配置官方密钥时，CurseForge 自动使用 MCIM。镜像优先时优先查询 MCIM，无需填写密钥。</p>
        )}
      </section>
    </>
  )
}

function Settings({
  updates,
  setUpdates,
  initial,
  app,
  call,
  update,
  message,
  task,
  busy,
  inst,
  dictionary,
  setDictionary,
}) {
  const [form, set] = useState(app.config)
  const [section, tab] = useState(initial)
  const patch = (k) => (v) => set((f) => ({ ...f, [k]: v }))
  const save = async () => {
    const result = await call('settings', form)
    if (result) {
      update(result)
      message('设置已保存')
    }
    return !!result
  }
  const browse = async (kind) => {
    const value = await call('pick', { kind })
    if (value) patch(kind)(value)
  }
  const field = (title, k, placeholder) => (
    <label>
      {title}
      <div className="actions">
        <input placeholder={placeholder} value={form[k]} onChange={(e) => patch(k)(e.target.value)} />
        {['root', 'java'].includes(k) && <Icon title="浏览" icon={FolderOpen} onClick={() => browse(k)} />}
      </div>
    </label>
  )
  return (
    <>
      <div className="settingsTabs" role="group" aria-label="设置分类">
        {['内存与光影', '下载与镜像', '账号与环境', 'CurseForge', '语言与更新'].map((v) => (
          <button key={v} aria-pressed={section === v} onClick={() => tab(v)}>
            {v}
          </button>
        ))}
      </div>
      <div className="settingsBody">
        {section === '内存与光影' && <MemorySettings key={inst?.key} {...{ inst, app, form, patch }} />}
        {section === '下载与镜像' && (
          <DownloadSettings {...{ form, patch, inst, call, dictionary, setDictionary }} />
        )}
        {section === '账号与环境' && (
          <>
            <section className="card settings">
              <h3>
                <UserRound />
                游戏账号
              </h3>
              {app.account ? (
                <div className="row">
                  <b>{app.account} · Microsoft</b>
                  <button
                    onClick={async () => {
                      const data = await call('logout')
                      if (data) update(data)
                    }}
                  >
                    <LogOut />
                    退出登录
                  </button>
                </div>
              ) : (
                <>
                  {field('离线昵称', 'player', 'Player')}
                  <p>进入已有存档前，请确认账号与原启动器一致。离线昵称会影响玩家身份及背包数据。</p>
                  <details>
                    <summary>Microsoft 正版登录</summary>
                    {field('应用客户端 ID', 'client', '输入已获 Minecraft API 授权的应用 ID')}
                    <p>使用系统浏览器完成授权，回调地址为 http://localhost，仅在本次会话中使用登录信息。</p>
                    <button
                      disabled={busy || !form.client}
                      onClick={async () => {
                        if (await save()) task('login')
                      }}
                    >
                      <LogIn />
                      保存并登录
                    </button>
                  </details>
                </>
              )}
            </section>
            <section className="card settings">
              <h3>
                <MonitorCog />
                游戏环境
              </h3>
              {field('本地游戏目录（按版本隔离）', 'root', '.minecraft')}
              <p>识别 versions 下的实例。新建实例与整合包保存在棉眠的数据目录中。</p>
              <label>
                Java 运行时
                <Select value={form.java} onChange={patch('java')}>
                  <option value="">自动匹配游戏所需版本</option>
                  {Object.entries(app.java).map(([path, v]) => (
                    <option key={path} value={path}>
                      Java {v} · {path}
                    </option>
                  ))}
                  {form.java && !app.java[form.java] && <option value={form.java}>{form.java}</option>}
                </Select>
              </label>
              {field('自定义 Java 路径', 'java', '留空自动选择 java.exe')}
            </section>
          </>
        )}
        {section === '语言与更新' && (
          <UpdateSettings {...{ updates, setUpdates, app, call, form, patch, task, busy }} />
        )}
        {section === 'CurseForge' && <CFConfig {...{ app, call, update, message, busy }} />}
      </div>
      <footer className="settingsFoot">
        <span>Cottonap · 棉眠 v{app.version} · Java Edition</span>
        <button className="primary" onClick={save}>
          <Check />
          {form.language !== app.config.language
            ? form.language === 'en'
              ? 'Save settings'
              : '保存设置'
            : t('保存设置')}
        </button>
      </footer>
    </>
  )
}
createRoot(document.getElementById('root')).render(<App />)
