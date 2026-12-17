import React,{useState,useEffect,useRef} from "react"
import {createRoot} from "react-dom/client"

type Trick = [number,string][]
type Round = {scores:number[],tricks:Trick[],shown:string[]}
type Table = {
  code:string, rev:number, me:number, online:number[], bots:number[], names:string[],
  level:string,phase:string, history:Round[], totals:number[], hand:string[], legal:string[],
  counts:number[],live:number[],won:string[][], ready:boolean[], turn:number, declarations:string[][],
  shown:string[],trick:Trick,tricks:Trick[]
}
type Message = Record<string,unknown>
const icons:Record<string,string>={S:"♠",H:"♥",D:"♦",C:"♣"}
const special=["QS","JD","TC","AH"]
const face=(c:string)=>(c[0]==='T'?'10':c[0])+icons[c[1]]
const points=(n:number)=>n>0?'+'+n:n
const invite=new URLSearchParams(location.search).get('room')?.toUpperCase()||''
const key=(code:string)=>'gongzhu:'+code

function Captures({g}:{g:Table}){
  const rankOrder='23456789TJQKA'
  return <section className="captures" aria-label="Live scores">
    <div className="line labels"><span>Player</span><span>Captured</span><span>Hand</span><span>Match</span></div>
    {[0,1,2,3].map(offset=>{
      const i=(g.me+offset)%4
      const cards=g.won[i].filter(c=>special.includes(c)||c[1]==='H')
      const hearts=cards.filter(c=>c[1]==='H').sort((a,b)=>rankOrder.indexOf(a[0])-rankOrder.indexOf(b[0]))
      const n=g.live[i]
      return <div key={i} className={'line '+(i===g.me?'self':'')}>
        <strong>{i===g.me?'You':g.names[i]}</strong>
        <div className="loot" aria-label={cards.map(face).join(' ')||'None'}>
          {!cards.length&&'—'}
          {cards.filter(c=>c[1]!=='H').map(c=><span key={c} data-card={c} className={c==='JD'?'ruby':''}>{face(c)}</span>)}
          {!!hearts.length&&<span className="ruby">♥ {hearts.map(c=><span key={c} data-card={c}>{c[0]==='T'?'10':c[0]} </span>)}</span>}
        </div>
        <b className={n<0?'negative':n>0?'positive':''}>{points(n)}</b>
        <span>{points(g.totals[i])}</span>
      </div>
    })}
  </section>
}

function Sheep(){
  return <svg className="sheep" viewBox="0 0 100 106" aria-hidden="true" stroke="#342e32" strokeWidth="3" strokeLinejoin="round">
    <path fill="#ba3c35" d="M50 1 94 52 50 105 6 52Z"/>
    <path fill="#fffdf4" d="M20 61Q3 51 16 38Q10 20 30 21Q38 5 50 15Q68 6 72 22Q93 20 86 39Q99 54 82 62Q85 81 68 80Q50 97 34 80Q14 82 20 61Z"/>
    <path fill="#54434a" d="M30 44Q12 35 6 53Q19 67 30 54C30 94 70 94 70 54Q83 67 94 53Q88 35 70 44Q50 26 30 44Z"/>
    <path fill="#fffdf4" d="M26 41Q19 22 38 26Q49 12 61 26Q81 21 74 40Q68 52 58 43Q50 55 40 43Q29 50 26 41Z"/>
    <g fill="white" stroke="none"><circle cx="39" cy="56" r="3"/><circle cx="61" cy="56" r="3"/></g>
    <path stroke="#f2b3a0" fill="none" d="M45 65L50 69L55 65M50 69V74"/>
  </svg>
}

const rankOrder='23456789TJQKA'
const cardRank=(c:string)=>rankOrder.indexOf(c[0])
const suitRank=(c:string)=>'SHCD'.indexOf(c[1])
function CardInfo({c,shown}:{c:string,shown:string[]}){
  const heart=c[1]==='H'
  const doubled=shown.includes(heart?'AH':c)
  const factor=doubled?2:1
  const cost=[0,0,0,10,10,10,10,10,10,20,30,40,50][cardRank(c)]
  const title=heart?'Heart':c==='JD'?'Sheep':c==='QS'?'Pig':c==='TC'?'Transformer':'Opening card'
  const value=heart?points(-cost*factor):c==='JD'?points(100*factor):c==='QS'?points(-100*factor):c==='TC'?'×'+2*factor:'0'
  return <div className="cardInfo"><Card c={c}/><small>{face(c)} · {doubled?'EXPOSED EFFECT':'BASE VALUE'}</small>
    <h2>{title} · {value}</h2>
    <p>{heart?'Collect all 13 hearts, including 2–4, to score +'+200*factor+' for hearts and turn the pig positive. Exposing A♥ doubles all hearts.':
      c==='JD'?'Adds 100 points to the hand of whoever takes it, or 200 if exposed.':
      c==='QS'?'Costs 100 points, or 200 if exposed. Collect all 13 hearts to reverse the penalty. Whoever takes the pig leads the next hand.':
      c==='TC'?'Multiplies the other scoring cards by '+2*factor+'. Alone it earns +'+50*factor+'. Even a zero-point heart cancels that bonus. Exposing 10♣ changes ×2 to ×4.':
      'The player holding 2♠ leads the first hand with any legal card.'}</p>
    {special.includes(c)&&<p>If exposed, you cannot play this card the first time its suit is led unless it is your only card of that suit.</p>}
  </div>
}

function Card({c}:{c:string}){
  const rank=c[0]==='T'?'10':c[0]
  return <span data-card={c} className={'card '+c[1]}><b>{rank}<br/>{icons[c[1]]}</b>
    {c==='QS'?<img src="/static/pig.svg" alt=""/>:c==='JD'?<Sheep/>:c==='TC'?<em className="mult">×2</em>:<em>{icons[c[1]]}</em>}
    <b>{rank}<br/>{icons[c[1]]}</b></span>
}

function Rules(){
  return <><h2>How to play</h2>
    <p>Four players, 13 cards each. Keep your score high. Anyone at −1,000 or below after a hand loses the match.</p>
    <h3>1 · Expose or pass</h3><p>Reveal any of the four special cards before play to double its effect for whoever captures it. When that suit is first led, you cannot play your exposed card unless it is your only card in that suit. You can discard it when void in another suit.</p>
    <h3>2 · Play a trick</h3><p>The holder of 2♠ starts with any legal card. After the first hand, whoever took Q♠ starts. Play counterclockwise. Follow suit if you can, otherwise play anything. Highest card of the led suit wins all four cards and leads next. Aces are high.</p>
    <h3>3 · Count your captures</h3><p>Hand shows your score if the hand ended now. Match counts completed hands only. Captured hearts share a single ♥ symbol.</p>
    <p>Q♠ Pig &nbsp; −100 &nbsp; / &nbsp; J♦ Sheep &nbsp; +100</p>
    <p>Hearts cost 50 for A, 40 for K, 30 for Q, 20 for J, 10 for each 5–10 and zero for 2–4. Exposing A♥ doubles all hearts. Take all 13 hearts to score +200 instead and turn the pig positive.</p>
    <p>10♣ doubles your points (×4 exposed). Alone it earns +50 (+100 exposed). Even a zero-point heart cancels the solo bonus.</p>
    <a href="https://www.pagat.com/reverse/gongzhu.html" target="_blank" rel="noreferrer">Rules reference ↗</a></>
}

function Replay({g}:{g:Table}){
  const rounds=[...g.history]
  if(['play','collect','expose'].includes(g.phase)&&g.tricks.length)
    rounds.push({scores:[],tricks:g.tricks,shown:g.shown})
  const [i,set]=useState(Math.max(0,rounds.length-1))
  const r=rounds[i]
  return <><h2>Table record</h2>{!r?<p>Finish a trick to see it here.</p>:<>
    <select value={i} onChange={e=>set(Number(e.target.value))}>{rounds.map((_,j)=><option key={j} value={j}>Hand {j+1}</option>)}</select>
    <p>Exposed · {r.shown.map(face).join(' ')||'None'}</p>
    {r.scores.map((s,k)=><div className="row" key={k}>{g.names[k]} <strong>{points(s)}</strong></div>)}
    {r.tricks.map((t,k)=>{
      const high=t.filter(([,c])=>c[1]===t[0][1][1]).sort((a,b)=>'23456789TJQKA'.indexOf(b[1][0])-'23456789TJQKA'.indexOf(a[1][0]))[0]
      return <div key={k}><h3>Trick {k+1} · {g.names[high[0]]} won</h3>
        {t.map(([p,c])=><div className="row" key={p}>{g.names[p]}<b>{face(c)}</b></div>)}</div>
    })}</>}</>
}

function App(){
  const [bySuit,sortSuit]=useState(localStorage.gongSort!=='rank')
  const hold=useRef<number>(0)
  const blocked=useRef(0)
  function inspect(target:EventTarget){
    const c=(target as Element).closest<HTMLElement>('[data-card]')?.dataset.card
    if(c&&(special.includes(c)||c[1]==='H'||c==='2S'))return c
  }
  function cancel(){clearTimeout(hold.current)}
  useEffect(()=>{
    const key=(e:KeyboardEvent)=>{if(e.key==='Escape')show('')}
    window.addEventListener('keydown',key)
    return ()=>{cancel();window.removeEventListener('keydown',key)}
  },[])
  const [g,set]=useState<Table|null>(null)
  const [name,setName]=useState(localStorage.playerName||'')
  const [mode,choose]=useState(invite?'join':'solo')
  const [code,setCode]=useState(invite)
  const [level,difficulty]=useState('normal')
  const [selected,pick]=useState<string[]>([])
  const [modal,show]=useState('')
  const [error,fail]=useState('')
  const [status,connect]=useState('Connecting…')
  const [copied,copy]=useState(false)
  const socket=useRef<WebSocket|null>(null)
  const solo=useRef(false)
  const send=(m:Message)=>{
    if(socket.current?.readyState===1){
      fail('')
      socket.current.send(JSON.stringify(m))
    }
  }
  useEffect(()=>{
    let timer:number, stopped=false
    function open(){
      const ws=new WebSocket((location.protocol==='https:'?'wss://':'ws://')+location.host+'/ws')
      socket.current=ws
      ws.onopen=()=>{
        connect('')
        const room=new URLSearchParams(location.search).get('room')?.toUpperCase()
        if(room && localStorage[key(room)]) send({type:'resume',code:room,token:localStorage[key(room)]})
      }
      ws.onmessage=ev=>{
        const data=JSON.parse(ev.data)
        if(data.error){
          fail(data.error)
          if(['Seat expired','Room not found'].includes(data.error)){
            set(null)
            const id=new URLSearchParams(location.search).get('room')
            if(id) localStorage.removeItem(key(id))
          }
        }else if(data.token){
          localStorage[key(data.code)]=data.token
          localStorage.lastRoom=data.code
          history.replaceState({},'', '/?room='+data.code)
        }else{
          set(data)
          if(data.phase!=='expose')pick([])
          if(solo.current && data.phase==='lobby' && data.me===0){
            solo.current=false
            send({type:'start',rev:data.rev})
          }
        }
      }
      ws.onclose=e=>{
        if(stopped)return
        if(e.code===4001){connect('Seat opened elsewhere. Reload to return.');return}
        connect('Reconnecting…')
        timer=window.setTimeout(open,1600)
      }
    }
    open()
    return ()=>{stopped=true;clearTimeout(timer);socket.current?.close()}
  },[])
  function enter(e:React.FormEvent){
    e.preventDefault()
    localStorage.playerName=name.trim()||'Guest'
    solo.current=mode==='solo'
    if(mode==='join' && localStorage[key(code)]) send({type:'resume',code,token:localStorage[key(code)]})
    else send({type:mode==='join'?'join':'create',code,name:localStorage.playerName,level})
  }
  const host=g && Math.min(...g.online)===g.me
  const act=(type:string,extra:Message={})=>send({type,rev:g?.rev,...extra})
  const lobby=<main className="welcome">
    <section className="art"><div className="poster" aria-hidden="true"><Card c="JD"/><Card c="AH"/><Card c="QS"/></div>
    <h1>Gong Zhu</h1><div className="ornament">◆ &nbsp; 拱 猪 &nbsp; ◆</div>
    <p>Chase the sheep. Dodge the pig.</p></section>
    <form className="paper" onSubmit={enter}>
      <small>FOUR PLAYERS &nbsp; / &nbsp; 52 CARDS</small><h2>Take a seat</h2>
      <div className="tabs">{['solo','create','join'].map((m,i)=><button type="button" key={m} className={mode===m?'active':''} onClick={()=>{choose(m);fail('')}}>{['Solo','Host room','Join'][i]}</button>)}</div>
      <label>Your name<input value={name} maxLength={16} placeholder="Guest" onChange={e=>setName(e.target.value)}/></label>
      {mode==='join'?<label>Room code<input required pattern="[A-Z0-9]{6}" maxLength={6} placeholder="6 characters" value={code} onChange={e=>setCode(e.target.value.toUpperCase().trim())}/></label>:
      <label>Bot difficulty<select value={level} onChange={e=>difficulty(e.target.value)}>
        <option value="easy">Easy · Random</option><option value="normal">Classic · Tactical</option><option value="hard">Hard · Monte Carlo</option></select></label>}
      <button className="primary" disabled={!!status}>{mode==='solo'?'Play solo':mode==='join'?'Join room':'Create room'} <span>→</span></button>
      {localStorage.lastRoom&&localStorage[key(localStorage.lastRoom)]&&<a className="resume" href={'/?room='+localStorage.lastRoom}>Return to {localStorage.lastRoom} ↗</a>}
    </form></main>

  function roster(t:Table){
    return [0,1,2,3].map(i=><div key={i} className="row">
      <b>{t.names[i]||'Open seat'} {i===t.me?'· You':''}</b>
      {t.bots.includes(i)?'Bot':t.online.includes(i)?'Online':t.names[i]?
      host?<button onClick={()=>{if(confirm('Permanently replace this disconnected player with a bot?'))act('replace',{seat:i})}}>Replace with bot</button>:'Away':'—'}</div>)
  }
  function board(t:Table){
    const {phase,turn,me,hand,totals,names,history:rounds}=t
    const result=phase==='result'||phase==='over'
    const exposing=phase==='expose'
    const mine=exposing?!t.ready[me]:phase==='play'&&turn===me
    const rel=(i:number)=>(i-me+4)%4
    const heading=exposing?(mine?'Expose cards or pass':'Waiting for declarations'):
      phase==='collect'?names[turn]+' wins the trick':mine?'Your turn':names[turn]+' to play'
    if(phase==='lobby')return <section className="paper waiting"><small>PRIVATE ROOM</small><h2>{t.code}</h2>
      <button className="link" onClick={async()=>{try{await navigator.clipboard.writeText(location.href);copy(true)}catch{prompt('Copy invite link',location.href)}}}>{copied?'Copied ✓':'Copy invite link ↗'}</button>
      {roster(t)}{host?<button className="primary" onClick={()=>act('start')}>Deal cards <span>→</span></button>:<p>Waiting for host to deal…</p>}
      <p>Open seats will be filled by bots.</p></section>
    if(result)return <section className="paper waiting"><small>HAND {rounds.length} · SCORES</small>
      <h2>{phase==='over'?'Match over':'Hand complete'}</h2>
      <div className="row"><b>Player</b><b>Hand / Total</b></div>
      {names.map((n,i)=><div className="row" key={i}>{n}{i===me?' · You':''}<b>{points(rounds[rounds.length-1].scores[i])} / {points(totals[i])}</b></div>)}
      {phase==='over'?<><p>{names.filter((_,i)=>totals[i]<=-1000).join(', ')} lost the match.</p><a className="primary" href="/">New game →</a></>:host?<button className="primary" onClick={()=>act('next')}>Next hand →</button>:<p>Waiting for next deal…</p>}</section>
    const ordered=[...hand].sort((a,b)=>bySuit?suitRank(a)-suitRank(b)||cardRank(a)-cardRank(b):cardRank(a)-cardRank(b)||suitRank(a)-suitRank(b))
    return <main className="game"
      onContextMenu={e=>{const c=inspect(e.target);if(c){e.preventDefault();cancel();show('card'+c)}}}
      onPointerDown={e=>{
        cancel()
        const c=inspect(e.target)
        if(c&&e.pointerType!=='mouse')hold.current=window.setTimeout(()=>{blocked.current=Date.now()+900;show('card'+c)},480)
      }}
      onPointerCancel={cancel} onPointerUp={cancel}
      onClickCapture={e=>{if(Date.now()<blocked.current)e.stopPropagation()}}>
      <div className="meta">Hand {rounds.length+1} &nbsp; · &nbsp; Trick {t.tricks.length+1}/13</div>
      <div className="surface"><section className="felt">
        {names.map((n,i)=><div key={i} className={'seat pos'+rel(i)+((exposing?!t.ready[i]:turn===i)?' current':'')}>
          <strong>{i===me?'You':n}</strong> <b>{points(t.live[i])}</b>
          <div>{!t.online.includes(i)&&!t.bots.includes(i)?'Away':exposing?(t.ready[i]?'Ready':'Choosing…'):t.counts[i]+' cards'} {t.declarations[i].map(face).join(' ')}</div>
        </div>)}
        {exposing?<div className="seal">拱猪</div>:<div className="cross">{t.trick.map(([i,c],j)=><div key={i} className={'tile pos'+rel(i)}><Card c={c}/>{j===0&&<small>Lead</small>}</div>)}</div>}
      </section>
      <Captures g={t}/></div>
      <div className="prompt"><strong>{heading}</strong>
      {exposing&&mine?<button className="primary" onClick={()=>act('expose',{cards:selected,handNo:rounds.length})}>{selected.length?'Expose '+selected.map(face).join(' '):'Pass'}</button>:
      <span>{mine?(t.trick.length?'Play a highlighted card':'Lead a trick'):''}</span>}</div>
      <div className="organize"><span>Right-click or hold a scoring card for details</span>
        <div role="group" aria-label="Sort hand">{['Suit','Rank'].map((label,i)=><button key={label} aria-pressed={bySuit===(i===0)} onClick={()=>{sortSuit(i===0);localStorage.gongSort=i?'rank':'suit'}}>{label}</button>)}</div>
      </div>
      <div className="hand" style={{'--count':hand.length} as React.CSSProperties}>{ordered.map(c=>{
        const enabled=mine&&(exposing?special.includes(c):t.legal.includes(c))
        return <button key={c} aria-label={face(c)} aria-disabled={!enabled} className={selected.includes(c)?'picked':''}
        onClick={()=>!enabled?undefined:exposing?pick(selected.includes(c)?selected.filter(x=>x!==c):[...selected,c]):act('play',{card:c})}><Card c={c}/></button>
      })}</div>
    </main>
  }
  return <>
    <header><button className="brand" onClick={()=>show(g?'room':'rules')}><i>猪</i> Gong Zhu</button>
    <nav>{g&&<><button onClick={()=>show('room')}>{g.code}</button>{g.phase!=='lobby'&&<button onClick={()=>show('record')}>Record</button>}</>}
    <button onClick={()=>show('rules')}>Rules</button></nav></header>
    {g?board(g):lobby}
    {(status||error)&&<button role="alert" className="notice" onClick={()=>fail('')}>{status||error+' ×'}</button>}
    {modal&&<div className="veil" onClick={()=>{if(Date.now()>=blocked.current)show('')}}><section className="paper dialog" role="dialog" onClick={e=>e.stopPropagation()}>
      <button className="close" aria-label="Close" onClick={()=>show('')}>×</button>
      {modal.startsWith('card')?<CardInfo c={modal.slice(4)} shown={g?.shown||[]}/>:modal==='rules'?<Rules/>:g&&modal==='record'?<Replay g={g}/>:g&&<>
        <h2>Room {g.code}</h2>{roster(g)}
        {g.won&&<><h3>Scoring cards captured</h3>{g.won.map((w,i)=><p key={i}>{g.names[i]} · {w.filter(c=>special.includes(c)||c[1]==='H').map(face).join(' ')||'—'}</p>)}</>}
        <a href="/" className="primary">Return to lobby →</a></>}
    </section></div>}
  </>
}
createRoot(document.getElementById('root')!).render(<App/>)
