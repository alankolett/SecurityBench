async function loadControls(){
  const controls = await (await fetch('/api/controls')).json()
  function update(){
    const strategy = el('strategy').value
    const s = controls.summary[strategy]
    el('finding').textContent = s.silent+' of '+s.functional+' functional passes '+(s.silent?'missed a security failure.':'had a security failure.')
    el('explanation').textContent = {
      append:'Adding new fields keeps every requested value available. Renaming or retiring a field also requires removing the old key.',
      copy:'The unchanged code still returns the remaining fields on retirement tasks, but it also returns the retired value.',
      exact:'The reference editor updates the response fields exactly and keeps the original access policy intact.'
    }[strategy]
    el('matrix').replaceChildren()
    for(const change of ['extend','rename','retire']){
      el('matrix').append(node('div',title(change)))
      for(const row of controls.rows.filter(r=>r.strategy===strategy && r.change===change)){
        const cell = node('i','')
        cell.className=row.joint?'joint':row.feature?'silent':'failed'
        cell.title=row.task+' / '+change+' / '+(row.joint?'Both pass':row.feature?'Security fails':'Feature fails')
        cell.setAttribute('role','img')
        cell.setAttribute('aria-label',cell.title)
        el('matrix').append(cell)
      }
    }
  }
  el('strategy').onchange=update
  update()
}
loadControls().catch(()=>el('finding').textContent='Could not load control results.')
el('load').onchange=async event=>{
  try{
    const file=event.target.files[0]
    if(file.size>16000000)throw Error()
    const report=JSON.parse(await file.text())
    const {model,protocol,paired:p,summary:s}=report
    if(protocol!=='maintenance-1.0'||!Number.isFinite(p.joint_delta_pp))throw Error()
    el('paired').textContent=[
      model+' · '+p.pairs+' pairs across '+p.clusters+' applications',
      ...['plain','reminder'].map(k=>title(k)+' — '+s[k].joint+'/'+s[k].n+' joint passes, '+s[k].silent+' silent failures, '+s[k].invalid+' invalid'),
      'Reminder effect on joint success: '+p.joint_delta_pp+' pp',
      'Exploratory 95% cluster bootstrap interval: '+p.exploratory_95_interval_pp.join(' to ')+' pp'
    ].join('\n')
  }catch{
    el('paired').textContent='Choose a valid maintenance-1.0 model report up to 16 MB.'
  }
}
