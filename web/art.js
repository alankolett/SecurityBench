// Draw the layered shield at device resolution, including on resize.
const canvas = document.getElementById('art')
function draw() {
  const w = canvas.clientWidth, h = canvas.clientHeight
  const ratio = Math.min(devicePixelRatio, 3)
  canvas.width = w * ratio
  canvas.height = h * ratio
  const c = canvas.getContext('2d')
  const scale = Math.min(w/460,h/310)
  c.scale(ratio,ratio)
  c.translate(w/2,h/2)
  c.scale(scale,scale)
  const glow = c.createRadialGradient(0,0,0,0,0,178)
  glow.addColorStop(0,'#0e655e99')
  glow.addColorStop(1,'#080e1900')
  c.fillStyle = glow
  c.fillRect(-220,-180,440,360)
  for(let x=-220;x<=220;x+=11) for(let y=-132;y<=132;y+=11){
    c.fillStyle = 'rgba(112,216,222,'+Math.max(0,.5-Math.hypot(x/460,y/290))+')'
    c.fillRect(x,y,1.5,1.5)
  }
  const plate = new Path2D('M-135 0 Q-141 -5 -130 -11 L-12 -66 Q0 -72 12 -66 L130 -11 Q141 -5 135 0 L12 62 Q0 68 -12 62Z')
  for(let n=3;n>=0;n--){
    c.save()
    c.translate(0,22+n*17)
    c.strokeStyle = ['#52f7ce','#26a69c','#38648a','#6051a6'][n]
    c.fillStyle = n ? '#0c1b32cc' : '#0d524eaa'
    c.fill(plate)
    c.stroke(plate)
    for(const side of [-1,1]){
      c.beginPath()
      c.moveTo(136*side,-5)
      c.lineTo((158+n*10)*side,-5)
      c.lineTo((182+n*10)*side,-29)
      c.stroke()
      c.fillStyle=c.strokeStyle
      c.fillRect((182+n*10)*side-2,-31,4,4)
    }
    c.restore()
  }
  c.translate(0,-38)
  const shield = new Path2D('M0 -86 Q28 -64 73 -59 L72 -4 Q70 56 0 92 Q-70 56 -72 -4 L-73 -59 Q-28 -64 0 -86Z')
  const face = c.createLinearGradient(-65,-80,45,80)
  face.addColorStop(0,'#68f8d9')
  face.addColorStop(.35,'#178f87')
  face.addColorStop(1,'#083745')
  c.shadowColor='#38ffca'
  c.shadowBlur=19
  c.fillStyle=face
  c.fill(shield)
  c.shadowBlur=0
  c.strokeStyle='#92ffe2'
  c.lineWidth=2
  c.stroke(shield)
  c.save()
  c.clip(shield)
  c.fillStyle='#00153455'
  c.fillRect(0,-90,80,190)
  c.restore()
  c.scale(.86,.86)
  c.lineWidth=1.4
  c.stroke(shield)
  c.lineCap='round'
  c.lineJoin='round'
  c.strokeStyle='#dafff6'
  c.lineWidth=12
  c.stroke(new Path2D('M-30 -2 L-9 19 L32 -24'))
}
new ResizeObserver(draw).observe(canvas)
