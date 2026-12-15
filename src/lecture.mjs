// Seekable, deterministic motion graphics. Geometry follows the spoken beat;
// no fabricated numbers or full narration duplicated on screen.
const clamp = x => Math.max(0, Math.min(1, x));
const out = x => 1 - (1 - clamp(x)) ** 3;
function label(c, s, x, y, size=30, color='#101D35', max=340) {
  c.font = `700 ${size}px Inter, "Noto Sans Bengali"`; c.fillStyle=color; c.textAlign='center';
  c.fillText(s, x, y, max);
}
function card(c,x,y,w,h,fill='#FFFFFF',stroke='#D7E1EF') {
  c.save();c.shadowColor='#18356618';c.shadowBlur=24;c.shadowOffsetY=12;
  c.fillStyle=fill;c.strokeStyle=stroke;c.lineWidth=2;
  c.beginPath();c.roundRect(x-w/2,y-h/2,w,h,22);c.fill();c.shadowBlur=0;c.shadowOffsetY=0;c.stroke();c.restore();
}
function reveal(c,t,delay,x,y,fn) {
  const p=out((t-delay)/.7); if(!p)return;
  c.save();c.globalAlpha*=p;c.translate(x,y+45*(1-p));c.scale(.88+.12*p,.88+.12*p);fn();c.restore();
}
function link(c,x,y,a,b,p,color) {
  c.strokeStyle=color;c.lineWidth=4;c.beginPath();c.moveTo(x,y);c.lineTo(x+(a-x)*clamp(p),y+(b-y)*clamp(p));c.stroke();
  if(p>0){ const k=p%1;c.fillStyle=color;c.beginPath();c.arc(x+(a-x)*k,y+(b-y)*k,7,0,Math.PI*2);c.fill(); }
}
function symbol(c,type,x,y,color) {
  c.save();c.translate(x,y);c.strokeStyle=color;c.lineWidth=7;c.lineCap='round';c.lineJoin='round';c.beginPath();
  if(type==='check'){c.moveTo(-22,0);c.lineTo(-5,18);c.lineTo(28,-22);}
  else if(type==='diamond'){c.moveTo(0,-36);c.lineTo(30,0);c.lineTo(0,36);c.lineTo(-30,0);c.closePath();}
  else {c.moveTo(-25,0);c.lineTo(25,0);c.moveTo(12,-12);c.lineTo(25,0);c.lineTo(12,12);c.moveTo(-12,-12);c.lineTo(-25,0);c.lineTo(-12,12);}
  c.stroke();c.restore();
}
export function drawLecture(c,beat,t,portrait,index,images=new Map()) {
  const ink='#111D34', blue=beat.accent||'#0055FF', mint='#00A899';
  const labels=(beat.labels?.length?beat.labels:beat.text.split(' ')).slice(0,4);
  const type=beat.visual||'focus';
  // Both formats share a 1440 x 900 stage; portrait stacks the presenter below.
  c.save();c.translate(portrait?540:960,portrait?690:500);
  c.scale(portrait?.64:1,portrait?.64:1);
  const enter=out(t/.85);c.translate(0,25*(1-enter));
  c.scale(.97+.03*enter+Math.min(t,12)*.0015,.97+.03*enter+Math.min(t,12)*.0015);
  c.globalAlpha=enter;
  // Low-contrast depth planes drift independently of foreground objects.
  const halo=c.createRadialGradient(0,80,20,0,80,670);
  halo.addColorStop(0,'#DDEBFF80');halo.addColorStop(1,'#FFFFFF00');
  c.fillStyle=halo;c.fillRect(-730,-210,1460,700);
  c.save();c.strokeStyle='#0055FF0D';c.lineWidth=1;
  for(let i=0;i<7;i++){const y=-170+i*85+Math.sin(t*.2)*8;c.beginPath();c.moveTo(-680,y);c.lineTo(680,y);c.stroke();}
  c.restore();
  label(c,String(index+1).padStart(2,'0')+'  /  '+type.toUpperCase(),0,-350,18,blue,900);
  // Headline reveals by word, as a single concise title above the diagram.
  const title=beat.text.split(' '), count=Math.min(title.length,Math.floor(t*7)+1);
  label(c,title.slice(0,count).join(' '),0,-260,65,ink,1350);
  c.strokeStyle=blue;c.lineWidth=5;c.beginPath();c.moveTo(-75,-220);c.lineTo(-75+150*out((t-.2)/.65),-220);c.stroke();
  const cueDelay=i=>Math.min(2+i*.3,Math.max(.55+i*.25,beat.wordCues?.find(w=>w.text.replace(/[^\w'-]/g,'')===labels[i])?.time??(.55+i*.35)));
  if(beat.referenceImage && images.has(beat.referenceImage)) {
    reveal(c,t,.3,0,80,()=>{
      card(c,0,0,1270,450);
      const image=images.get(beat.referenceImage),s=Math.min(1190/image.width,350/image.height);
      c.drawImage(image,-image.width*s/2,-image.height*s/2-15,image.width*s,image.height*s);
      label(c,beat.referenceLabel,0,190,21,ink,1170);
    });
  } else if(beat.codeExample?.length) {
    reveal(c,t,.3,-140,90,()=>{
      card(c,0,0,970,420,ink,ink);
      label(c,beat.codeLanguage+'  /  code fragment',0,-165,20,'#A8C7FF',850);
      c.textAlign='left';c.font='26px "JetBrains Mono"';
      beat.codeExample.slice(0,7).forEach((line,i)=>{
        const p=out((t-.8-i*.16)/.35);c.globalAlpha=p;
        c.fillStyle=i%2?'#9CDDD0':'#DEEAFF';c.fillText(line,-435,-110+i*44,870);
      });c.globalAlpha=1;
    });
    const tech=beat.technologies?.find(x=>images.has(x.logo));
    reveal(c,t,.6,490,50,()=>{
      card(c,0,0,220,220);if(tech){const img=images.get(tech.logo),s=Math.min(150/img.width,150/img.height);c.drawImage(img,-img.width*s/2,-img.height*s/2,img.width*s,img.height*s);}
      else symbol(c,'check',0,0,blue);
    });
  } else if(type==='interface') {
    reveal(c,t,.3,0,85,()=>{
      card(c,0,0,650,390,ink,ink);card(c,0,8,620,340,'#F1F5FC');
      for(let i=0;i<3;i++)reveal(c,t,.9+i*.35,-175+i*175,-70,()=>{
        card(c,0,0,150,115,i===0?blue:'#FFFFFF');label(c,labels[i%labels.length],0,8,22,i===0?'#FFFFFF':ink,130);
      });
      for(let i=0;i<3;i++){c.fillStyle='#CFDAE9';c.fillRect(-260,35+i*38,420*out((t-1.1-i*.22)/.8),12);}
      const x=-210+Math.sin(t*.8)*110,y=65+Math.cos(t*.8)*40;
      c.fillStyle=mint;c.beginPath();c.moveTo(x,y);c.lineTo(x+12,y+30);c.lineTo(x+20,y+15);c.closePath();c.fill();
    });
    // Foreground UI tiles spring out of the screen with overlapping timing.
    for(let i=0;i<2;i++)reveal(c,t,1.6+i*.4,i?390:-390,i?155:-20,()=>{
      c.rotate((i?1:-1)*.06);card(c,0,0,210,130,i?mint:blue,i?mint:blue);
      if(i)symbol(c,'check',0,0,'#FFFFFF');else label(c,'{ }',0,17,55,'#FFFFFF',180);
    });
  } else if(type==='comparison') {
    for(let i=0;i<2;i++)reveal(c,t,.35+i*.4,i?330:-330,70,()=>{
      card(c,0,0,500,340,i?'#E9F8F5':'#EDF2FA');
      label(c,labels[i%labels.length],0,-95,38,i?mint:blue,440);
      for(let j=0;j<3;j++){ const p=out((t-.9-j*.25-i*.2)/.8);card(c,0,-20+j*65,370*p,35,i?'#B6E6D8':'#CED9EB');}
    });
    symbol(c,'arrows',0,85,blue);
  } else if(type==='timeline') {
    link(c,-560,100,560,100,(t-.45)/1.8,blue);
    labels.forEach((s,i)=>reveal(c,t,cueDelay(i),-540+i*1080/Math.max(1,labels.length-1),100,()=>{
      card(c,0,0,56,56,blue,blue);label(c,s,0,i%2?125:-90,31,ink,270);
      c.strokeStyle=blue;c.beginPath();c.moveTo(0,i%2?28:-28);c.lineTo(0,i%2?75:-55);c.stroke();
    }));
  } else if(type==='network') {
    labels.forEach((s,i)=>{
      const a=i*Math.PI*2/labels.length-Math.PI/2, x=Math.cos(a)*440,y=100+Math.sin(a)*230;
      link(c,0,100,x,y,Math.max(0,(t-cueDelay(i))*.9),blue+'85');
      reveal(c,t,cueDelay(i),x,y,()=>{card(c,0,0,250,90);label(c,s,0,10,28,ink,225);});
    });
    reveal(c,t,.2,0,100,()=>{card(c,0,0,145,145,blue,blue);label(c,'+',0,20,65,'#FFFFFF');});
  } else if(type==='pipeline') {
    const items=labels.slice(0,3);
    items.forEach((s,i)=>{
      const x=-450+i*450;
      if(i<items.length-1)link(c,x+150,90,x+300,90,Math.max(0,t-1-i*.5),blue);
      reveal(c,t,cueDelay(i),x,90,()=>{
        card(c,0,0,300,260,i===1?ink:'#FFFFFF');
        if(i===0)label(c,'{ }',0,-10,80,blue,230);else symbol(c,i===1?'diamond':'check',0,-35,i===1?'#FFFFFF':blue);
        label(c,s,0,88,29,i===1?'#FFFFFF':ink,270);
      });
    });
  } else {
    // A central concept assembles from orbiting fragments, then supporting words settle.
    for(let i=0;i<6;i++){
      const a=i*Math.PI/3+t*.13,r=210+25*Math.sin(t*.6+i);
      c.save();c.translate(Math.cos(a)*r,100+Math.sin(a)*r*.65);c.rotate(a);
      card(c,0,0,35,35,i%2?mint:blue,i%2?mint:blue);c.restore();
    }
    reveal(c,t,.3,0,100,()=>{card(c,0,0,360,170,ink,ink);label(c,labels[0],0,15,48,'#FFFFFF',320);});
    labels.slice(1).forEach((s,i)=>reveal(c,t,cueDelay(i+1),-420+i*420,330,()=>label(c,s,0,0,30,ink,350)));
  }
  const techs=(beat.technologies||[]).filter(x=>images.has(x.logo)).slice(0,3);
  if(techs.length && !beat.codeExample?.length) techs.forEach((tech,i)=>reveal(c,t,.45+i*.2,(i-(techs.length-1)/2)*300,435,()=>{
    card(c,0,0,270,105);
    const img=images.get(tech.logo),s=Math.min(64/img.width,64/img.height);
    c.drawImage(img,-112,-img.height*s/2,img.width*s,img.height*s);
    label(c,tech.name,38,10,25,ink,170);
  }));
  // A short accent sweep marks entry, rather than a full-screen flash.
  const sweep=clamp(t/1.1);if(sweep<1){c.globalAlpha=.3*Math.sin(sweep*Math.PI);c.fillStyle=blue;c.fillRect(-700+1400*sweep,-190,3,530);}
  c.restore();
}
