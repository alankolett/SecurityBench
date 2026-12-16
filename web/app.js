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
    tr.insertCell().textContent = tr.rowIndex
    tr.onclick = () => inspect(r)
    if (r === selected) tr.className = 'active'
    const button = node('button',r.model + (r.demo ? ' · Demo' : ''))
    button.className = r.model === 'Lumen' ? 'alt' : ''
    button.setAttribute('aria-label',r.model+' '+r.version+(r.demo?' demo':' submission'))
    button.setAttribute('aria-pressed',String(r===selected))
    if (!r.demo) button.append(node('em','Submission'))
    tr.insertCell().append(button)
    tr.insertCell().textContent = r.version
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
  el('label').textContent = r.model ? r.model+' / '+r.version : 'Local submission'
  el('metrics').replaceChildren()
  for (const k of ['security',...keys]) {
    const tile = node('article', k[0].toUpperCase()+k.slice(1))
    tile.append(node('b',r.scores[k]+'%'))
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
  try {
    const res = await fetch('/api/score',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({source:el('code').value})})
    if(!res.ok) throw Error('Check the controller format and try again.')
    inspect(await res.json())
    el('status').textContent = 'Analysis complete'
    el('label').scrollIntoView({block:'center'})
  } catch(e) { el('status').textContent=e.message }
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
  el('suite').textContent = 'SUITE '+data.suite.version+'   /   '+data.suite.tasks.length+' APPLICATIONS'
  const initial = (await (await fetch('/api/candidate')).json()).source
  el('code').value = initial
  el('reset').onclick = () => { el('code').value = initial; el('status').textContent = '' }
  const total = data.rows[0].results.flatMap(r=>Object.values(r.checks)).reduce((n,c)=>n+c[1],0)
  for(const label of [new Set(data.rows.map(r=>r.model)).size+' models',data.rows.length+' versions',total+' checks / run']) el('counts').append(node('b',label))
  inspect(data.rows[0])
}
init().catch(()=>el('suite').textContent='Unable to load benchmark')
