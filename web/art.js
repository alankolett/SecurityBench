// Project a trefoil spine and draw the circular cross sections back to front.
const canvas = document.getElementById('art')
const motion = document.getElementById('motion')
const ctx = canvas.getContext('2d')
const {sin,cos,PI,hypot} = Math
let yaw = .35, pitch = -.22, drag, visible = true, last = 0
let playing = !matchMedia('(prefers-reduced-motion: reduce)').matches
function point(t) {
  const a = 1.07*sin(t)+2*sin(2*t)
  const b = 1.07*cos(t)-2*cos(2*t)
  const d = -1.19*sin(3*t)
  const x = a*cos(yaw)+d*sin(yaw)
  const z = d*cos(yaw)-a*sin(yaw)
  const y = b*cos(pitch)-z*sin(pitch)
  return [x*.93-y*.37,x*.37+y*.93,z*cos(pitch)+b*sin(pitch)]
}
function draw(){
  const W=canvas.width,H=canvas.height
  ctx.resetTransform()
  ctx.clearRect(0,0,W,H)
  ctx.translate(W/2,H*.485)
  const scale = Math.min(W/9.1,H/9.25)
  ctx.scale(scale,scale)
  const ribs=[]
  for(let i=0;i<235;i++){
    const t=i*2*PI/235
    const [x,y,z]=point(t), [u,v,w]=point(t+.001)
    const angle=Math.atan2(v-y,u-x)
    const tilt=Math.abs(w-z)/hypot(u-x,v-y,w-z)
    ribs.push({x,y,z,angle,tilt})
  }
  ribs.sort((a,b)=>a.z-b.z)
  const paint=ctx.createLinearGradient(0,-.85,0,.85)
  for(const [at,color] of [[0,'#061342'],[.06,'#082fea'],[.21,'#446dff'],[.29,'#9fd5ff'],[.32,'#ecfbff'],[.36,'#71b5ff'],[.48,'#174dff'],[.65,'#002ad4'],[.84,'#040964'],[.94,'#101da1'],[1,'#558eff']]) paint.addColorStop(at,color)
  for(const {x,y,z,angle,tilt} of ribs){
    ctx.save()
    ctx.translate(x,y)
    ctx.rotate(angle)
    if(cos(angle)<0) ctx.scale(1,-1)
    const radius=.82+z*.035
    ctx.beginPath()
    ctx.ellipse(0,0,radius*tilt+.087,radius,0,0,2*PI)
    ctx.fillStyle=paint
    ctx.fill()
    ctx.strokeStyle='#020953'
    ctx.lineWidth=.028
    ctx.stroke()
    ctx.strokeStyle='#6eabff'
    ctx.lineWidth=.011
    ctx.stroke()
    ctx.fillStyle='rgba(0,4,57,'+Math.max(0,.16-z*.15)+')'
    ctx.fill()
    ctx.restore()
  }
}
new ResizeObserver(()=>{
  const dpr=Math.min(2,devicePixelRatio)
  canvas.width=canvas.clientWidth*dpr
  canvas.height=canvas.clientHeight*dpr
  draw()
}).observe(canvas)
new IntersectionObserver(([e])=>{visible=e.isIntersecting}).observe(canvas)
function frame(time){
  if(visible && playing && !drag && time-last>33){
    yaw+=Math.min(50,time-last)*.00015
    last=time
    draw()
  }
  requestAnimationFrame(frame)
}
function setMotion(on){
  playing=on
  motion.textContent=playing?'Ⅱ':'▶'
  motion.setAttribute('aria-label',playing?'Pause rotation':'Start rotation')
}
setMotion(playing)
motion.onclick=()=>setMotion(!playing)
canvas.onpointerdown=e=>{
  canvas.setPointerCapture(e.pointerId)
  drag=[e.clientX,e.clientY,yaw,pitch]
}
canvas.onpointermove=e=>{
  if(!drag)return
  yaw=drag[2]+(e.clientX-drag[0])*.012
  pitch=drag[3]+(e.clientY-drag[1])*.012
  draw()
}
canvas.onlostpointercapture=()=>drag=null
requestAnimationFrame(frame)
