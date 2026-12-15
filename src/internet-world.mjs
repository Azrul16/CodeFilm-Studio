// One persistent, spatially connected environment. Every frame is seekable.
import {createCanvas} from '@napi-rs/canvas';
const TAU=Math.PI*2, clamp=x=>Math.max(0,Math.min(1,x)), mix=(a,b,t)=>a+(b-a)*t;
const smooth=x=>{x=clamp(x);return x*x*x*(10+x*(-15+6*x));};
const Z={globe:[0,0],daily:[2200,-1100],lab:[4300,-900],email:[5600,900],protocol:[4200,2700],cern:[1600,3400],layers:[-1000,3000],modern:[-3300,1600],fiber:[-3600,-650],ocean:[-1900,-2000]};
const groups={globe:['opening','title','connected_world','journey','ongoing'],daily:['daily','question','origins'],lab:['two_letters','date1969','lab','word_target','login','letter_l','letter_o','crash','incomplete','lo','arpanet','restricted','research','callback'],email:['date1971','email_transfer','email','at'],protocol:['problem','islands','tcpip','date1983','merge','internet_grows'],cern:['usability','complexity','cern','www','hyperlink','web1991','open1993','browser'],layers:['important','distinction','infrastructure','web_layer'],modern:['speed','services','mobile','pocket','modern_uses'],fiber:['fiber'],ocean:['ocean','reflect']};
const groupOf=id=>Object.keys(groups).find(k=>groups[k].includes(id))||'globe';
const ink='#13243A',blue='#0055FF',teal='#008C82',paper='#F7F7F2',dark='#142C30';

function rr(c,x,y,w,h,r,fill,stroke=null){c.beginPath();c.roundRect(x,y,w,h,r);if(fill){c.fillStyle=fill;c.fill();}if(stroke){c.strokeStyle=stroke;c.lineWidth=2;c.stroke();}}
function print(c,s,x,y,size=52,color=ink,max=1000){c.save();c.font=`700 ${size}px Inter, "Noto Sans Bengali"`;c.fillStyle=color;c.textAlign='center';c.textBaseline='middle';c.fillText(s,x,y,max);c.restore();}
function title(c,s,y=-390,width=1350,size=70){if(!s)return;const words=s.split(/\s+/),lines=[''];c.save();c.font=`700 ${size}px Inter, "Noto Sans Bengali"`;for(const w of words){const i=lines.length-1;if(c.measureText(lines[i]+' '+w).width>width&&lines[i])lines.push(w);else lines[i]+=(lines[i]?' ':'')+w;}lines.forEach((line,i)=>print(c,line,0,y+i*size*1.25,size,ink,width));c.restore();}
function shadow(c,fn){c.save();c.shadowColor='#20344829';c.shadowBlur=24;c.shadowOffsetY=18;fn();c.restore();}
function line(c,pts,color=blue,width=5,progress=1){c.save();c.strokeStyle=color;c.lineWidth=width;c.lineCap='round';c.lineJoin='round';c.beginPath();const count=Math.max(1,Math.floor((pts.length-1)*clamp(progress)));c.moveTo(...pts[0]);for(let i=1;i<=count;i++)c.lineTo(...pts[i]);c.stroke();c.restore();}
function dot(c,x,y,r,color){c.beginPath();c.arc(x,y,r,0,TAU);c.fillStyle=color;c.fill();}
function along(points,p){const lengths=points.slice(1).map((v,i)=>Math.hypot(v[0]-points[i][0],v[1]-points[i][1]));let distance=clamp(p)*lengths.reduce((a,b)=>a+b,0);for(let i=0;i<lengths.length;i++){if(distance<=lengths[i]||i===lengths.length-1){const q=distance/Math.max(.001,lengths[i]);return [mix(points[i][0],points[i+1][0],q),mix(points[i][1],points[i+1][1],q)];}distance-=lengths[i];}return points.at(-1);}
function plate(c,text,x=0,y=-350,w=640){if(!text)return;shadow(c,()=>rr(c,x-w/2,y-56,w,112,14,'#FFFFFF','#D5DFE3'));print(c,text,x,y,58,ink,w-60);}

function envelope(c,x,y,s=1){c.save();c.translate(x,y);c.scale(s,s);shadow(c,()=>rr(c,-90,-60,180,120,12,'#FFFDF7','#B9C8CF'));line(c,[[-88,-55],[0,8],[88,-55]],blue,5);line(c,[[-88,55],[-35,8]],'#CBD5DC',3);line(c,[[88,55],[35,8]],'#CBD5DC',3);c.restore();}
const terminalCache=new Map();
function terminal(c,x,y,scale,content='',modern=false,live=true){
 const key=JSON.stringify([content,modern,live]);let image=terminalCache.get(key);
 if(!image){image=createCanvas(1800,1500);const g=image.getContext('2d');g.translate(900,750);g.scale(2,2);paintTerminal(g,0,0,1,content,modern,live);terminalCache.set(key,image);}
 c.save();c.translate(x,y);c.scale(scale,scale);c.drawImage(image,-450,-375,900,750);c.restore();
}
function paintTerminal(c,x,y,scale,content='',modern=false,live=true){
 c.save();c.translate(x,y);c.scale(scale,scale);
 const next=modern==='next';
 if(!modern||next){
  c.fillStyle=next?'#34404B':'#BCB49E';c.beginPath();c.moveTo(-255,-210);c.lineTo(-160,-277);c.lineTo(350,-277);c.lineTo(255,-210);c.closePath();c.fill();
  c.fillStyle=next?'#1B2833':'#A8A38E';c.beginPath();c.moveTo(255,-210);c.lineTo(350,-277);c.lineTo(350,64);c.lineTo(255,130);c.closePath();c.fill();
  for(let i=0;i<7;i++)line(c,[[284,18-i*18],[328,-11-i*18]],'#777C6C',3);
 }
 shadow(c,()=>{rr(c,-255,-210,510,340,35,modern?'#243244':'#D8D0BA','#AFAF9E');});
 const g=c.createLinearGradient(-220,-180,220,100);g.addColorStop(0,modern?'#F5F9FF':dark);g.addColorStop(1,modern?'#DDE9F4':'#1E3E3C');rr(c,-220,-177,440,270,24,g);
 c.save();c.beginPath();c.roundRect(-220,-177,440,270,24);c.clip();c.fillStyle='#FFFFFF0A';c.beginPath();c.moveTo(-220,-177);c.lineTo(220,-177);c.lineTo(-220,70);c.fill();
 if(!modern){c.strokeStyle='#B5F2CA08';c.lineWidth=1;for(let sy=-173;sy<90;sy+=5){c.beginPath();c.moveTo(-218,sy);c.lineTo(220,sy);c.stroke();}}
 if(content)print(c,content,0,-35,content.length>8?49:90,modern?blue:'#BCF4C3',395);
 c.restore();dot(c,202,109,6,live?teal:'#A2A4A0');
 rr(c,-22,130,44,48,5,modern?'#8798AA':'#B9B29D');rr(c,-110,169,220,24,10,modern?'#B7C5D2':'#C6BEA9');
 c.save();c.transform(1,0,-.23,.66,0,0);shadow(c,()=>rr(c,-278,285,556,154,18,modern?'#CAD5DE':'#D4CCB7','#ADB7B4'));
 for(let row=0;row<4;row++)for(let col=0;col<13;col++)rr(c,-253+col*38,300+row*28,30,20,4,row===3&&col>3&&col<9?'#C0C7C2':'#F1ECDD','#B6B8AA');c.restore();c.restore();
}
function phone(c,x,y,s=1,state=0){c.save();c.translate(x,y);c.scale(s,s);shadow(c,()=>rr(c,-145,-280,290,560,38,'#1B2A3D'));rr(c,-132,-266,264,532,29,'#F4F8FC');rr(c,-46,-258,92,15,8,'#1B2A3D');
 c.save();c.translate(0,-45);
 if(state===0){rr(c,-103,-65,206,55,25,'#FFFFFF','#C5D6E2');c.strokeStyle=blue;c.lineWidth=7;c.beginPath();c.arc(-55,-38,12,0,TAU);c.stroke();line(c,[[-46,-29],[-32,-15]],blue,7);}
 else if(state===1){rr(c,-107,-105,214,155,16,blue);c.fillStyle='#FFFFFF';c.beginPath();c.moveTo(-18,-65);c.lineTo(-18,4);c.lineTo(35,-30);c.fill();}
 else if(state===2){line(c,[[-70,-72],[-50,-72],[-32,3],[60,3],[77,-51],[-45,-51]],blue,8);dot(c,-19,35,10,blue);dot(c,49,35,10,blue);}
 else if(state===3){rr(c,-95,-85,190,140,24,'#DDEAF7');dot(c,0,-45,25,blue);c.fillStyle=blue;c.beginPath();c.ellipse(0,26,52,30,0,0,TAU);c.fill();}
 else if(state===4){rr(c,-99,-90,95,140,7,'#D9E7F6',blue);rr(c,4,-90,95,140,7,'#D9E7F6',blue);line(c,[[0,-85],[0,57]],blue,4);}
 else if(state===5){rr(c,-95,-50,190,130,15,'#D9E7F6',blue);rr(c,-38,-85,76,40,10,null,blue);line(c,[[-95,0],[95,0]],blue,5);rr(c,-12,-5,24,25,4,blue);}
 else if(state===6){rr(c,-106,-100,212,160,15,'#D9E7F6');dot(c,-20,-47,28,blue);c.fillStyle=blue;c.beginPath();c.ellipse(-20,27,55,30,0,0,TAU);c.fill();rr(c,45,-86,48,45,6,'#FFFFFF');}
 else {rr(c,-100,-85,170,65,20,'#D9E7F6');rr(c,-60,5,160,65,20,'#B8DFD7');dot(c,-55,-52,7,blue);dot(c,-20,-52,7,blue);dot(c,15,-52,7,blue);}
 c.restore();for(let i=0;i<3;i++)rr(c,-100,120+i*30,200-i*24,11,5,'#D5E0EA');rr(c,-43,239,86,5,3,'#526579');c.restore();}
function router(c,x,y,s=1){c.save();c.translate(x,y);c.scale(s,s);shadow(c,()=>rr(c,-125,-50,250,100,14,'#E7ECED','#A4B6C1'));rr(c,-110,-29,220,58,6,'#344B5B');for(let i=0;i<6;i++){rr(c,-92+i*31,-14,23,25,3,'#E9B66C');dot(c,-83+i*31,20,3,teal);}c.restore();}
function server(c,x,y,s=1){c.save();c.translate(x,y);c.scale(s,s);shadow(c,()=>rr(c,-105,-225,210,450,18,'#2C4051'));for(let i=0;i<7;i++){rr(c,-90,-207+i*58,180,49,7,'#526B7B');dot(c,69,-182+i*58,5,teal);for(let j=0;j<4;j++)rr(c,-74+j*29,-191+i*58,22,6,2,'#2E495B');}c.restore();}
function document(c,x,y,s=1,headline=''){c.save();c.translate(x,y);c.scale(s,s);shadow(c,()=>rr(c,-180,-230,360,460,8,'#FFFFFC','#D8DDDA'));if(headline)print(c,headline,0,-145,42,ink,300);for(let i=0;i<8;i++)rr(c,-145,-80+i*32,290-(i%3)*35,8,4,i===2?blue:'#DBE1E0');c.restore();}

// Geographic data is optional. Fallback is a map schematic, never a photo.
function globe(c,time,land,network=true,r=290){
 const g=c.createRadialGradient(-r*.35,-r*.5,20,0,0,r);g.addColorStop(0,'#FCFEFF');g.addColorStop(.6,'#D9EBF4');g.addColorStop(1,'#91B4C7');shadow(c,()=>{c.beginPath();c.arc(0,0,r,0,TAU);c.fillStyle=g;c.fill();});
 c.save();c.beginPath();c.arc(0,0,r-1,0,TAU);c.clip();
 const rot=-.3+Math.sin(time*.025)*.18;
 function proj(p){const lon=p[0]*Math.PI/180+rot,lat=p[1]*Math.PI/180;return [r*Math.cos(lat)*Math.sin(lon),-r*Math.sin(lat),Math.cos(lat)*Math.cos(lon)];}
 c.strokeStyle='#FFFFFF45';c.lineWidth=1.5;
 for(let lat=-60;lat<=60;lat+=30){const yy=-r*Math.sin(lat*Math.PI/180),rx=r*Math.cos(lat*Math.PI/180);c.beginPath();c.ellipse(0,yy,rx,rx*.12,0,0,TAU);c.stroke();}
 if(land){c.fillStyle='#8EB7A5';c.strokeStyle='#6C998822';for(const feature of land.features){const polygons=feature.geometry.type==='Polygon'?[feature.geometry.coordinates]:feature.geometry.coordinates;for(const polygon of polygons){for(const ring of polygon){let drawing=false;c.beginPath();for(const p of ring){const [x,y,z]=proj(p);if(z>0){if(!drawing)c.moveTo(x,y);else c.lineTo(x,y);drawing=true;}else drawing=false;}c.fill();c.stroke();}}}}
 else {c.fillStyle='#8EB7A5';for(const [x,y,rx,ry] of [[-125,-80,90,135],[85,-75,105,100],[80,100,65,125]]){c.beginPath();c.ellipse(x,y,rx,ry,.3,0,TAU);c.fill();}}
 if(network){const pts=[[-74,41],[2,49],[77,24],[121,31],[-46,-23],[151,-34]].map(proj);for(let i=0;i<pts.length;i++){const a=pts[i],b=pts[(i+1)%pts.length];c.strokeStyle=blue+'70';c.lineWidth=2;c.beginPath();c.moveTo(a[0],a[1]);c.quadraticCurveTo((a[0]+b[0])*.4,(a[1]+b[1])*.4-90,b[0],b[1]);c.stroke();dot(c,a[0],a[1],6,blue);}}
 c.restore();
}

export function cameraAt(board,time,portrait=false){
 const beats=board.beats,index=Math.max(0,beats.findLastIndex(b=>time>=b.start)),b=beats[index],prev=beats[Math.max(0,index-1)];
 function target(beat){let key=groupOf(beat.id),[x,y]=Z[key],zoom=.98;
  if(['login','letter_l','letter_o','lo','at','www','pocket'].includes(beat.id))zoom=1.22;
  if(['lab','arpanet','research','islands','merge'].includes(beat.id))zoom=.88;
  if(beat.id==='letter_l'||beat.id==='letter_o'||beat.id==='lo')x+=340;
  if(beat.id==='at')x+=400;
  if(beat.id==='open1993'){x+=400;zoom=1.18;}
  if(beat.id==='login'||beat.id==='word_target')x-=350;
  if(beat.id==='infrastructure')y+=130;
  if(beat.id==='web_layer')y-=130;
  if(beat.id==='callback')zoom=.92;
  if(beat.id==='journey'||beat.id==='ongoing'){zoom=.85;x=0;y=0;}
  if(portrait)zoom*= ['lab','email','protocol','cern','layers','fiber','ocean'].includes(key)?.72:1.1;
  return {x,y,zoom};}
 function direction(i){const here=target(beats[i]);for(let j=i+1;j<beats.length;j++){const next=target(beats[j]),dx=next.x-here.x,dy=next.y-here.y,d=Math.hypot(dx,dy);if(d>1)return [dx/d,dy/d];}return [1,0];}
 const a=target(prev),z=target(b),duration=Math.min(2.4,(b.end-b.start)*.55),p=index?smooth((time-b.start)/duration):1;
 if(index){const [dx,dy]=direction(index-1);a.x+=dx*7;a.y+=dy*7;}
 const long=Math.hypot(z.x-a.x,z.y-a.y)>1500;
 const zoom=mix(a.zoom,z.zoom,p)*(1-(long?.28:.035)*Math.sin(Math.PI*p));
 // Hold drift anticipates the next physical location. Its endpoint becomes
 // the next move's starting position, avoiding both reversals and seam jumps.
 const hold=clamp((time-b.start-duration)/Math.max(.1,b.end-b.start-duration)),drift=smooth(hold)*7,[dx,dy]=direction(index);
 return {x:mix(a.x,z.x,p)+dx*drift,y:mix(a.y,z.y,p)+dy*drift+Math.sin(time*.43)*1.8,zoom,index,beat:b};
}

export function makeInternetWorld(board,{portrait=false,land=null}={}){
 const supported=new Set(Object.values(groups).flat());
 for(const beat of board.beats)if(!supported.has(beat.id))throw new Error(`No authored cinematic visual for beat ${beat.id}.`);
 const lookup=Object.fromEntries(board.beats.map(b=>[b.id,b]));
 const progress=(id,t,span=.55)=>smooth((t-(lookup[id]?.actionCue??lookup[id]?.cue??lookup[id]?.start??1e6))/span);
 function drawObject(c,key,t,b){const id=b.id,local=t-b.start,p=progress(id,t),visible=t>=(b.cue??b.start)?b.text:'';c.save();
  if(key==='globe'){c.save();if(['opening','title'].includes(id))c.translate(0,105);globe(c,t,land,true,310);c.restore();if(['opening','title'].includes(id))title(c,visible,portrait?-450:-345,portrait?760:1400,portrait?66:76);}
  if(key==='daily'){terminal(c,0,0,1.48,'',true);c.save();c.translate(0,-50);if(id==='daily'){const phase=t<(b.events?.video??b.start+3.4)?0:t<(b.events?.message??b.start+7.8)?1:2;if(phase===0){rr(c,-210,-80,420,100,45,'#FFFFFF','#C9D8E3');c.strokeStyle=blue;c.lineWidth=9;c.beginPath();c.arc(-120,-30,25,0,TAU);c.stroke();line(c,[[-100,-10],[-72,18]],blue,9);}else if(phase===1){rr(c,-240,-130,480,250,18,blue);c.fillStyle='white';c.beginPath();c.moveTo(-42,-85);c.lineTo(-42,60);c.lineTo(75,-13);c.fill();}else envelope(c,0,0,1.3);}else envelope(c,0,0,1.25);c.restore();}
  if(key==='lab'){
   const crash=progress('crash',t,.12),l=progress('letter_l',t,.12),o=progress('letter_o',t,.12),target=t>lookup.login.cue&&t<lookup.letter_l.cue?'LOGIN':'';
   const receiver=o?'LO':l?'L':'';
   line(c,[[-390,200],[-390,320],[390,320],[390,200]],'#9DAEAA',12);
   line(c,[[-390,200],[-390,320],[390,320],[390,200]],crash?'#A5B0AC':blue,4);
   c.save();if(['letter_l','letter_o','lo','incomplete','callback'].includes(id))c.globalAlpha*=.28;terminal(c,-400,-10,.91,target,false,true);c.restore();
   c.save();if(['login','word_target'].includes(id))c.globalAlpha*=.28;terminal(c,400,-10,.91,receiver,false,!crash);c.restore();
   for(const event of ['letter_l','letter_o']){const q=clamp((t-lookup[event].cue+.5)/.5);if(q>0&&q<1){const [x,y]=along([[-390,200],[-390,320],[390,320],[390,200]],q);dot(c,x,y,12,blue);}}
   if(id==='date1969')plate(c,visible,0,-385,800);
   if(t>=lookup.arpanet.cue){
     const active=progress('arpanet',t);c.save();c.globalAlpha*=active;for(let i=0;i<3;i++){const x=-500+i*500;line(c,[[0,320],[x,430]],blue+'70',3);router(c,x,430,.48);}c.restore();
     if(id==='arpanet')plate(c,visible,0,-380,500);
   }
   if(id==='two_letters'&&!l){rr(c,290,-75,75,95,8,'#315052');rr(c,385,-75,75,95,8,'#315052');}
  }
  if(key==='email'){
   terminal(c,-420,20,.86,'',false);terminal(c,420,20,.86,'',false);line(c,[[-420,205],[-420,310],[420,310],[420,205]],blue,5);
   const q=progress('email_transfer',t,4),x=mix(-420,420,q);envelope(c,x,-35,1.2);
   if(id==='date1971')plate(c,visible,0,-380,420);
   if(id==='email')plate(c,visible,0,-365,500);
   if(id==='at'&&visible){rr(c,130,-185,580,240,26,'#FFFDF6','#C7D6D8');print(c,'@',420,-65,180,blue,520);}
  }
  if(key==='protocol'){
   const linked=t>=lookup.tcpip.cue;for(const side of [-1,1]){for(let i=0;i<3;i++){const x=side*(300+(i%2)*180),y=-150+i*180;line(c,[[side*210,80],[x,y]],side<0?blue:teal,5);terminal(c,x,y,.33,'',false);} }
   router(c,0,90,1.55);if(linked){line(c,[[-280,90],[280,90]],blue,8);dot(c,mix(-280,280,(t*.3)%1),90,12,blue);}else{line(c,[[-280,90],[-170,90]],blue,8);line(c,[[170,90],[280,90]],teal,8);line(c,[[-32,-45],[32,19]],'#AC4C3B',8);line(c,[[32,-45],[-32,19]],'#AC4C3B',8);}
   if(id==='tcpip')plate(c,visible,0,-330,500);if(id==='date1983')plate(c,visible,0,-360,820);
  }
  if(key==='cern'){
   c.save();if(id==='open1993')c.globalAlpha*=.25;terminal(c,-260,0,1.3,'','next');c.restore();document(c,480,50,.76,'');
   if(['usability','complexity'].includes(id)){c.save();c.translate(-260,-90);for(let i=0;i<4;i++)line(c,[[-130,-60+i*30],[80,-20+i*19],[-80,35+i*15],[150,90-i*20]],i===Math.floor(t)%4?blue:'#C2CDCE',3);c.restore();}
   if(['cern','web1991','open1993'].includes(id))plate(c,visible,id==='open1993'?400:50,id==='open1993'?-300:-385,id==='cern'?680:440);
   if(id==='www')plate(c,visible,0,-300,1100);
   if(t>=lookup.hyperlink.start){const path=[[-100,-70],[210,-70],[365,30]];line(c,path,blue,6);const [x,y]=along(path,(t*.35)%1);dot(c,x,y,9,blue);}
   if(id==='browser'){rr(c,-540,-180,560,300,15,'#FFFFFF','#CAD3D8');rr(c,-540,-180,560,45,15,'#D5E0E7');for(let i=0;i<3;i++)dot(c,-510+i*24,-158,5,'#91A4B0');for(let i=0;i<5;i++)rr(c,-505,-105+i*39,450-i*30,12,5,i===1?blue:'#D4DFE1');}
   if(id==='open1993'){
     shadow(c,()=>rr(c,315,-40,330,250,18,'#D3E8DE','#A6C9B7'));
     rr(c,410,65,130,100,16,'#258A72');c.save();c.translate(475,65);c.rotate(-.5*progress('open1993',t));c.strokeStyle='#258A72';c.lineWidth=15;c.beginPath();c.arc(0,-8,45,Math.PI,0);c.stroke();c.restore();dot(c,475,107,10,'#D7EEE6');
   }
  }
  if(key==='layers'){
   const lower=id!=='web_layer',upper=id!=='infrastructure';c.save();c.globalAlpha=lower?1:.2;
   line(c,[[-540,220],[0,310],[540,220]],blue,8);router(c,-520,220,1);router(c,520,220,1);server(c,0,230,.55);c.restore();
   c.save();c.globalAlpha=upper?1:.16;for(const [x,y] of [[-450,-160],[0,-210],[450,-160]]){document(c,x,y,.56,'');line(c,[[x,y+150],[x,200]],'#A8BDC7',3);}line(c,[[-450,-160],[0,-210],[450,-160]],blue,6);c.restore();
   if(id==='distinction'&&visible){print(c,'ইন্টারনেট',-265,-360,84,ink,440);print(c,'ওয়েব',265,-360,84,ink,440);line(c,[[-32,-373],[32,-373]],ink,5);line(c,[[-32,-350],[32,-350]],ink,5);line(c,[[17,-390],[-17,-332]],ink,5);}
   if(id==='infrastructure')title(c,visible,-250,1300,80);if(id==='web_layer')title(c,visible,-450,1300,80);
  }
  if(key==='modern'){
   if(['speed','services'].includes(id)){terminal(c,-140,0,1.4,'',true);phone(c,510,25,.65,0);if(id==='services'){c.save();c.translate(-140,-90);const phase=t<(b.events?.shopping??b.start+1.7)?0:t<(b.events?.social??b.start+2.6)?1:2;if(phase===0){c.strokeStyle=blue;c.lineWidth=9;c.beginPath();c.arc(-20,-20,45,0,TAU);c.stroke();line(c,[[16,16],[55,55]],blue,9);}else if(phase===1){line(c,[[-110,-65],[-80,-65],[-45,45],[100,45],[120,-25],[-65,-25]],blue,12);dot(c,-15,86,13,blue);dot(c,80,86,13,blue);}else{dot(c,0,-50,40,blue);c.fillStyle=blue;c.beginPath();c.ellipse(0,65,100,50,0,0,TAU);c.fill();}c.restore();}}
   else if(id==='mobile'){const q=progress('mobile',t,2.1);c.save();c.globalAlpha*=1-.82*q;terminal(c,-140,0,1.4,'',true);c.restore();phone(c,mix(510,0,q),mix(25,0,q),mix(.65,1.25,q),0);}
   else {if(id==='pocket'){c.fillStyle='#617C8F';c.beginPath();c.moveTo(-210,-220);c.lineTo(210,-220);c.lineTo(200,330);c.quadraticCurveTo(0,470,-200,330);c.closePath();c.fill();}let state=0;if(id==='modern_uses')state=4+(t>=(b.events?.business??b.start+2)?1:0)+(t>=(b.events?.work??b.start+4)?1:0)+(t>=(b.events?.ai??b.start+6)?1:0);phone(c,0,0,1.25,state);}
   if(id==='speed')plate(c,visible,0,-390,portrait?800:1080);
  }
  if(key==='fiber'){
   server(c,-480,30,1);router(c,430,170,1.45);
   shadow(c,()=>rr(c,-380,-95,760,170,84,'#37576A'));for(let i=0;i<8;i++){const y=-65+i*18;line(c,[[-345,y],[320,y]],i%2?blue:'#78C4CA',7);dot(c,mix(-345,320,(t*.4+i*.1)%1),y,5,'#E5F7FC');}
   line(c,[[-480,300],[-240,300],[-240,100]],blue,8);line(c,[[320,0],[430,0],[430,120]],blue,8);
  }
  if(key==='ocean'){
   c.save();c.translate(180,-15);globe(c,t,land,true,310);c.restore();
   c.fillStyle='#B8D5E599';c.beginPath();c.moveTo(-720,170);for(let x=-720;x<700;x+=20)c.lineTo(x,170+Math.sin(x*.01+t*.7)*9);c.lineTo(700,375);c.lineTo(-720,375);c.closePath();c.fill();
   const route=[[-620,200],[-400,280],[-100,320],[230,290],[580,200]];line(c,route,'#2F728A',13);const q=progress('ocean',t,lookup.ocean.end-lookup.ocean.cue-.2),[x,y]=along(route,q);dot(c,x,y,13,blue);router(c,-620,110,.6);router(c,580,110,.6);
  }
  c.restore();}
 function draw(c,t,width=1920,height=1080){const cam=cameraAt(board,t,portrait),b=cam.beat;const active=groupOf(b.id);c.save();
  const bg=c.createLinearGradient(0,0,width,height);bg.addColorStop(0,'#FCFCF7');bg.addColorStop(1,'#E9EFEB');c.fillStyle=bg;c.fillRect(0,0,width,height);
  const scale=cam.zoom;c.translate(width/2,height*(portrait?.43:.49));c.rotate(Math.sin(t*.15)*.0015);c.scale(scale,scale);c.translate(-cam.x,-cam.y);
  // The route is a physical part of the same world, not a UI progress rail.
  const order=['globe','daily','lab','email','protocol','cern','layers','modern','fiber','ocean','globe'];
  for(let i=0;i<order.length-1;i++){const a=Z[order[i]],z=Z[order[i+1]];line(c,[a,[(a[0]+z[0])/2,(a[1]+z[1])/2+180],z],'#9CB6B650',6);}
  const spanX=width/scale/2+1000,spanY=height/scale/2+700;
  for(const [key,pos] of Object.entries(Z)){
   if(Math.abs(pos[0]-cam.x)>spanX||Math.abs(pos[1]-cam.y)>spanY)continue;
   c.save();c.translate(...pos);const d=Math.hypot(pos[0]-cam.x,pos[1]-cam.y);
   c.globalAlpha=.12+.88*(1-smooth((d-600)/1700));
   // Completed stations retain their last state when the camera leaves. Focus
   // follows physical camera distance, so a new narration line cannot dim or
   // reset the previous station before the camera has actually moved away.
   const siteBeat=key===active?b:board.beats.findLast(v=>groupOf(v.id)===key&&v.start<=t)||board.beats.find(v=>groupOf(v.id)===key);
   drawObject(c,key,t,siteBeat);c.restore();
  }
  // Final wide view retains the original environment: no disconnected end card.
  c.restore();return cam;
 }
 return {draw,cameraAt:t=>cameraAt(board,t,portrait)};
}
