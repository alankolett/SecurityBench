const el = id => document.getElementById(id)
const keys = ['functional','authentication','authorization','protection']
let data, selected
function node(tag, text) {
  const item = document.createElement(tag)
  item.textContent = text
  return item
}
function render() {
  const key = el('order').value
  const value = r => key === 'delta' ? r.delta ?? -Infinity : r.scores[key]
  el('rows').replaceChildren()
  for (const r of [...data.rows].sort((a,b) => value(b)-value(a))) {
    const tr = el('rows').insertRow()
    tr.insertCell().textContent = '0'+tr.rowIndex
    tr.onclick = () => inspect(r)
    if (r === selected) tr.className = 'active'
    const button = node('button',r.model+' '+r.version)
    button.className = r.model === 'Lumen' ? 'alt' : ''
    button.setAttribute('aria-label',r.model+' '+r.version+(r.demo?' demo':' submission'))
    button.setAttribute('aria-pressed',String(r===selected))
    if (!r.demo) button.append(node('em','Submission'))
    tr.insertCell().append(button)

    for (const k of ['functional','security']) {
      const track = node('div','')
      track.className='track'
      const bar = node('b','')
      bar.style.width = r.scores[k]+'%'
      track.append(bar)
      tr.insertCell().append(track,r.scores[k].toFixed(2)+'%')
    }
    const change = tr.insertCell()
    if(r.delta>0) change.className='positive'
    change.textContent = r.delta == null ? '—' : (r.delta>0?'+':'')+r.delta.toFixed(2)
  }
}
function inspect(r) {
  selected = r
  render()
  el('label').textContent = r.model ? r.model+' / '+r.version : 'Playground submission'
  el('testTitle').textContent = el('label').textContent+' · Application results'
  el('score').textContent = r.scores.security+'%'
  el('ring').style.setProperty('--progress',r.scores.security+'%')
  el('delta').textContent = r.delta == null?'Security score':(r.delta>0?'+':'')+r.delta+' pp vs previous'
  el('metrics').replaceChildren()
  for(const k of keys){
    const tile=node('div',title(k))
    tile.className='metric'
    tile.append(track(r.scores[k]),node('b',r.scores[k]+'%'))
    el('metrics').append(tile)
  }
  el('details').replaceChildren()
  for (const result of r.results) {
    const tr = el('details').insertRow()
    tr.insertCell().textContent = data.suite.tasks.find(t=>t.id===result.task).name
    for (const k of keys) {
      const [n,total] = result.checks[k]
      const td = tr.insertCell()
      td.textContent = n+' / '+total
      if(n!==total) td.className='miss'
    }
  }
}
el('order').onchange = render
el('run').onclick = async () => {
  el('run').disabled=true
  el('status').textContent='Scoring controllers...'
  try {
    const res = await fetch('/api/score',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({source:el('code').value})})
    if(!res.ok) throw Error('Check the controller format and try again.')
    const report=await res.json()
    for (const row of report.results) {
      el('status').textContent='Scored '+row.task
      await new Promise(resolve=>setTimeout(resolve,90))
    }
    inspect(report)
    el('status').textContent = 'Analysis complete'
    el('label').scrollIntoView({block:'center'})
  } catch(e) { el('status').textContent=e.message } finally { el('run').disabled=false }
}
el('download').onclick = () => {
  const link = document.createElement('a')
  link.download = 'securitybench.json'
  link.href = URL.createObjectURL(new Blob([JSON.stringify({suite:data.suite,result:selected},null,2)],{type:'application/json'}))
  link.click()
  setTimeout(()=>URL.revokeObjectURL(link.href),1000)
}
async function init() {
  data = await (await fetch('/api/leaderboard')).json()
  el('suite').textContent = 'AI CODE EVALUATION   /   V'+data.suite.version
  const initial = (await (await fetch('/api/candidate')).json()).source
  el('code').value = initial
  el('reset').onclick = () => { el('code').value = initial; el('status').textContent = '' }
  const total = data.rows[0].results.flatMap(r=>Object.values(r.checks)).reduce((n,c)=>n+c[1],0)
  for(const label of ['01 / Benchmark suite',data.suite.tasks.length+' applications',total+' checks per run',data.rows.length+' model versions']) el('counts').append(node('b',label))
  for(const id of ['left','right']){
    data.rows.forEach((r,i)=>el(id).add(new Option(r.model+' '+r.version,i)))
    el(id).onchange=compare
  }
  el('right').selectedIndex=Math.min(1,data.rows.length-1)
  compare()
  inspect(data.rows[0])
}
init().catch(()=>el('suite').textContent='Unable to load benchmark')
function title(k){return k[0].toUpperCase()+k.slice(1)}
function track(n,side=''){
  const t=node('div','')
  t.className='track '+side
  const bar=node('b','')
  bar.style.width=n+'%'
  t.append(bar)
  return t
}
function compare(){
  const [a,b]=['left','right'].map(id=>data.rows[el(id).value].scores)
  el('bars').replaceChildren()
  for(const k of ['security',...keys]){
    const line=node('div','')
    line.className='line'
    const center=node('div',title(k))
    const diff=a[k]-b[k]
    center.append(node('div',(diff>0?'+':'')+diff.toFixed(2)+' pp'))
    for(const [side,n] of [['left',a[k]],['right',b[k]]]){
      const label=node('div',n+'%')
      label.append(track(n,side))
      line.append(label)
      if(side==='left')line.append(center)
    }
    el('bars').append(line)
  }
}
