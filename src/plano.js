/* ================== imagen o plano ================== */
const PDFJS='https://cdn.jsdelivr.net/npm/pdfjs-dist@4.10.38/build/';
const PAL=['#0e95cc','#f2a900','#2fa35a','#d0453f','#8a63d2','#00a3a3'];
let planoImg=null, planoSrc=null, pdfDoc=null, pdfName='';
function ensurePlanoImg(){
  if(!S.plano.src){planoImg=null;planoSrc=null;return null;}
  if(planoSrc!==S.plano.src){
    planoSrc=S.plano.src; const im=new Image(); planoImg=im;
    im.onload=()=>{ if(im!==planoImg)return; if(!S.plano.w||!S.plano.h){S.plano.w=im.naturalWidth;S.plano.h=im.naturalHeight;} cv.fitted=false; cvFit(); cvDraw(); if(cur==='informe'||cur==='superficies')renderAll(); };
    im.src=S.plano.src;
  }
  return planoImg;
}
function imgReady(){const im=ensurePlanoImg(); return !!(im&&im.complete&&im.naturalWidth&&S.plano.w);}
function mpp(){const e=S.plano.esc; if(!e||!e.a||!e.b||!(num(e.m)>0))return null; const d=Math.hypot(e.b[0]-e.a[0],e.b[1]-e.a[1]); return d>0?num(e.m)/d:null;}
function vecBearing(dx,dy){const th=deg(Math.atan2(dx,-dy)); return ((th-(num(S.plano.norte)||0))%360+360)%360;}
function bearingVec(b){const th=rad(b+(num(S.plano.norte)||0)); return [Math.sin(th),-Math.cos(th)];}
function deg360(b){return ((Math.round(b)%360)+360)%360;}
function angDiff(a,b){return Math.abs(((a-b)%360+540)%360-180);}

/* ---- geometría ---- */
function pip(p,poly){let c=false;for(let i=0,j=poly.length-1;i<poly.length;j=i++){const a=poly[i],b=poly[j];if(((a[1]>p[1])!==(b[1]>p[1]))&&(p[0]<(b[0]-a[0])*(p[1]-a[1])/(b[1]-a[1])+a[0]))c=!c;}return c;}
function segX(p1,p2,p3,p4){const d=(p2[0]-p1[0])*(p4[1]-p3[1])-(p2[1]-p1[1])*(p4[0]-p3[0]); if(Math.abs(d)<1e-12)return false; const t=((p3[0]-p1[0])*(p4[1]-p3[1])-(p3[1]-p1[1])*(p4[0]-p3[0]))/d, u=((p3[0]-p1[0])*(p2[1]-p1[1])-(p3[1]-p1[1])*(p2[0]-p1[0]))/d; return t>0&&t<1&&u>0&&u<1;}
function polyArea(P){let a=0;for(let i=0,j=P.length-1;i<P.length;j=i++)a+=(P[j][0]+P[i][0])*(P[j][1]-P[i][1]);return Math.abs(a/2);}
function centroid(P){let x=0,y=0;for(const p of P){x+=p[0];y+=p[1];}return [x/P.length,y/P.length];}
function rectIn(u0,v0,u1,v1,Q){
  const c=[[u0,v0],[u1,v0],[u1,v1],[u0,v1]];
  for(const p of c)if(!pip(p,Q))return false;
  for(const q of Q)if(q[0]>u0&&q[0]<u1&&q[1]>v0&&q[1]<v1)return false;
  for(let i=0,j=Q.length-1;i<Q.length;j=i++)for(let k=0;k<4;k++)if(segX(Q[j],Q[i],c[k],c[(k+1)%4]))return false;
  return true;
}
/* ¿el rectángulo toca el polígono Z? (vértices adentro o bordes que se cruzan) */
function rectHit(u0,v0,u1,v1,Z){
  const c=[[u0,v0],[u1,v0],[u1,v1],[u0,v1]];
  for(const q of Z)if(q[0]>=u0&&q[0]<=u1&&q[1]>=v0&&q[1]<=v1)return true;
  for(const p of c)if(pip(p,Z))return true;
  for(let i=0,j=Z.length-1;i<Z.length;j=i++)for(let k=0;k<4;k++)if(segX(Z[j],Z[i],c[k],c[(k+1)%4]))return true;
  return false;
}
function selfCross(P){const n=P.length;for(let i=0;i<n;i++)for(let j=i+2;j<n;j++){if(i===0&&j===n-1)continue;if(segX(P[i],P[(i+1)%n],P[j],P[(j+1)%n]))return true;}return false;}

/* ---- separación entre filas ---- */
function rowGap(s,d,l,bearing){
  if(!l)return {err:'Cargá las coordenadas del proyecto para calcular la separación entre filas.'};
  const t=rad(num(s.incl)||0), hh=d*Math.sin(t), doy=l.lat<0?172:355, hs=S.crit.filas==='10a14'?[10,12,14]:[12];
  const az=bearing!=null?bearing:(num(s.orient)||0); let g=0;
  for(const h of hs){const sp=sunPos(l.lat,doy,h); if(sp.alt<=1)return {err:'El sol queda muy bajo en invierno para este criterio.'};
    const len=hh*Math.max(0,Math.cos(rad(sp.az-az)))/Math.tan(rad(sp.alt)); if(len>g)g=len;}
  return {gap:g};
}

/* ---- distribución de paneles dentro del polígono ---- */
const layCache=new Map();
function layoutPoly(s){
  if(!s.poly||s.poly.length<3)return null;
  const m=mpp(); if(!m)return {err:'Marcá la escala de la imagen para poder medir.'};
  const pl=(num(S.panel.largo)||0)/1000, pw=(num(S.panel.ancho)||0)/1000;
  if(!pl||!pw)return {err:'Faltan las medidas del panel (paso 2).'};
  if(selfCross(s.poly))return {err:'El dibujo se cruza a sí mismo: corregí los vértices.'};
  const l=loc();
  const key=JSON.stringify([s.poly,s.edge,s.dir,s.incl,s.orient,s.montaje,s.disp,S.plano.esc,S.plano.norte,pl,pw,S.crit.retiro,S.crit.sep,S.crit.filas,S.crit.pasillo,S.crit.pasilloAncho,S.crit.bloque,S.crit.despeje,S.plano.zonas,l&&l.lat,s.bloq||null]);
  if(layCache.has(key))return layCache.get(key);
  const res=layoutCompute(s,m,pl,pw,l);
  if(layCache.size>80)layCache.clear(); layCache.set(key,res); return res;
}
/* normal hacia afuera del borde i del polígono */
function edgeNormal(P,i){
  const a=P[i], b=P[(i+1)%P.length]; let ex=b[0]-a[0], ey=b[1]-a[1]; const L=Math.hypot(ex,ey); if(L<1e-9)return null;
  ex/=L; ey/=L; let nx=-ey, ny=ex;
  const eps=Math.max(0.02,L*0.01), mid=[(a[0]+b[0])/2,(a[1]+b[1])/2];
  if(pip([mid[0]+nx*eps,mid[1]+ny*eps],P)){nx=-nx;ny=-ny;}
  return {nx,ny,L};
}
/* hacia dónde se ordenan las filas:
   techo inclinado: 1) la cumbrera, 2) el alero marcado, 3) el borde del dibujo que mejor coincide con la orientación;
   techo plano: 1) el borde marcado, 2) la orientación */
function faceInfo(s,P){
  const inc=s.montaje!=='plano', e=s.edge;
  const ridge=()=>{if(!(s.dir&&s.dir.length===2))return null; const L=Math.hypot(s.dir[0],s.dir[1]); if(L<1e-9)return null; const vx=s.dir[0]/L,vy=s.dir[1]/L; return {vx,vy,bearing:vecBearing(vx,vy),fromEdge:true,fromRidge:true};};
  if(inc){const r=ridge(); if(r)return r;}
  if(e!=null&&e>=0&&e<P.length){
    const n=edgeNormal(P,e); if(!n)return null; let {nx,ny}=n;
    if(!inc&&angDiff(vecBearing(nx,ny),num(s.orient)||0)>90){nx=-nx;ny=-ny;}
    return {vx:nx,vy:ny,bearing:vecBearing(nx,ny),fromEdge:true};
  }
  if(!inc){const r=ridge(); if(r)return r;}
  if(inc){ // sin cumbrera ni alero: el borde del techo (de los largos) que mira más cerca de la orientación cargada
    const o=num(s.orient)||0, ns=P.map((_,i)=>edgeNormal(P,i)), Lmax=Math.max(...ns.map(n=>n?n.L:0)); let best=null;
    for(const n of ns){if(!n||n.L<Lmax*0.25)continue; const d=angDiff(vecBearing(n.nx,n.ny),o);
      if(!best||d<best.d-2||(Math.abs(d-best.d)<=2&&n.L>best.n.L))best={d,n};}
    if(best)return {vx:best.n.nx,vy:best.n.ny,bearing:vecBearing(best.n.nx,best.n.ny),fromEdge:true,snapped:true};
  }
  const [vx,vy]=bearingVec(num(s.orient)||0); return {vx,vy,bearing:num(s.orient)||0,fromEdge:false};
}
/* pasillos: cada cuántas filas va un pasillo de mantenimiento (0 = ninguno) */
function aisleEvery(disp,rowsEst,flat){
  const c=S.crit.pasillo;
  if(c==null||c==='auto')return flat?0:(rowsEst>3?(disp==='vertical'?2:4):0);
  return Math.max(0,Math.floor(num(c)||0));
}
function aisleW(){return Math.max(0,num(S.crit.pasilloAncho)??60)/100;}
/* cortes a lo largo de la fila: bloques iguales de hasta crit.bloque metros, separados por un pasillo */
function blockBands(u0,u1){
  const Lmax=num(S.crit.bloque)||0, aw=aisleW(), U=u1-u0;
  if(!(Lmax>0)||U<=Lmax||aw<=0)return [];
  const nb=Math.ceil((U+aw)/(Lmax+aw)), bl=(U-(nb-1)*aw)/nb, out=[];
  for(let j=1;j<nb;j++){const a=u0+j*bl+(j-1)*aw; out.push([a,a+aw]);}
  return out;
}
function layoutCompute(s,m,pl,pw,l){
  const P=s.poly.map(p=>[p[0]*m,p[1]*m]);
  const fi=faceInfo(s,P); if(!fi)return {err:'El borde elegido no es válido.'};
  const ux=-fi.vy, uy=fi.vx, inc=s.montaje!=='plano', tilt=rad(num(s.incl)||0);
  const k=inc?1/Math.max(0.2,Math.cos(tilt)):1;
  const Q=P.map(p=>[p[0]*ux+p[1]*uy,(p[0]*fi.vx+p[1]*fi.vy)*k]);
  const ret=Math.max(40,num(S.crit.retiro)||50)/100-1e-6, sep=Math.max(0,num(S.crit.sep)||0)/100;
  // obstáculos dentro del techo: en las mismas coordenadas, con el despeje alrededor
  const dz=Math.max(0,num(S.crit.despeje)??50)/100, Zs=(S.plano.zonas||[]).filter(z=>z.poly&&z.poly.length>=3).map(z=>z.poly.map(p=>{const x=p[0]*m,y=p[1]*m; return [x*ux+y*uy,(x*fi.vx+y*fi.vy)*k];}));
  const zoneFree=(u0,v0,u1,v1)=>!Zs.some(Z=>rectHit(u0-dz,v0-dz,u1+dz,v1+dz,Z));
  let umin=Infinity,umax=-Infinity,vmin=Infinity,vmax=-Infinity;
  for(const q of Q){if(q[0]<umin)umin=q[0];if(q[0]>umax)umax=q[0];if(q[1]<vmin)vmin=q[1];if(q[1]>vmax)vmax=q[1];}
  const opts=s.disp==='auto'?['vertical','horizontal']:[s.disp];
  const aw=aisleW(), bands=blockBands(umin+ret,umax-ret);
  let best=null;
  for(const disp of opts){
    const d=disp==='vertical'?pl:pw, w=disp==='vertical'?pw:pl;
    let depth,pitch,gap=null;
    if(inc){depth=d;pitch=d+sep;}
    else{const g=rowGap(s,d,l,fi.bearing); if(g.err)return {err:g.err}; depth=d*Math.cos(tilt); gap=g.gap; pitch=depth+gap;}
    const gapR=inc?sep:gap, Na=aisleEvery(disp,Math.floor((vmax-vmin-2*ret+gapR)/pitch),!inc);
    const pu=w+sep, step=Math.max(0.02,Math.min(0.1,pu/12)), NV=6;
    let bd=null;
    for(let ov=0;ov<NV;ov++){
      const rects=[]; let rows=0,maxRow=0,ri=0;
      for(let v0=vmin+ret+ov*pitch/NV; v0+depth+ret<=vmax+1e-9; ri++){
        let cnt=0,u=umin+ret,run0=null,runEnd=null;
        while(u+w+ret<=umax+1e-9){
          const bnd=bands.find(b=>u<b[1]-1e-9&&u+w>b[0]+1e-9);
          if(bnd){u=bnd[1]; if(run0!=null){maxRow=Math.max(maxRow,runEnd-run0);run0=null;} continue;}
          if(rectIn(u-ret,v0-ret,u+w+ret,v0+depth+ret,Q)&&zoneFree(u,v0,u+w,v0+depth)){rects.push([u,v0,u+w,v0+depth,ri,bands.filter(b=>u>=b[1]-1e-9).length]);cnt++;
            if(run0!=null&&u-runEnd>sep+1e-6){maxRow=Math.max(maxRow,runEnd-run0);run0=null;}
            if(run0==null)run0=u; runEnd=u+w; u+=pu;}
          else u+=step;
          if(rects.length>6000)break;
        }
        if(run0!=null)maxRow=Math.max(maxRow,runEnd-run0);
        if(cnt)rows++;
        v0+=depth+((Na>0&&(ri+1)%Na===0)?Math.max(gapR,aw):gapR);
      }
      if(!bd||rects.length>bd.rects.length)bd={rects,rows,maxRow};
    }
    const cand={disp,n:bd.rects.length,rects:bd.rects,rows:bd.rows,rowLen:bd.maxRow,pitch:inc?null:pitch,gap,aisle:Na,blocks:bands.length+1};
    if(!best||cand.n>best.n)best=cand;
  }
  const toImg=(u,vp)=>{const v=vp/k;return [(u*ux+v*fi.vx)/m,(u*uy+v*fi.vy)/m];};
  const BQ=(s.bloq||[]).map(p=>{const x=p[0]*m,y=p[1]*m; return [x*ux+y*uy,(x*fi.vx+y*fi.vy)*k];}), blk=[];
  if(BQ.length){best.rects=best.rects.filter(r=>{const hit=BQ.some(q=>q[0]>=r[0]&&q[0]<=r[2]&&q[1]>=r[1]&&q[1]<=r[3]); if(hit)blk.push(r); return !hit;}); best.n=best.rects.length;}
  best.blocked=blk.map(r=>[toImg(r[0],r[1]),toImg(r[2],r[1]),toImg(r[2],r[3]),toImg(r[0],r[3])]);
  best.ubear=vecBearing(ux,uy);
  best.px=best.rects.map(r=>[toImg(r[0],r[1]),toImg(r[2],r[1]),toImg(r[2],r[3]),toImg(r[0],r[3])]);
  best.row=best.rects.map(r=>r[4]); best.blk=best.rects.map(r=>r[5]);
  // para armar las cadenas: cada lugar en metros a lo largo de la fila (u) y entre filas (v), los obstáculos
  // y hacia dónde caen sus sombras (al sur en el hemisferio sur)
  best.uv=best.rects.map(r=>[r[0],r[1],r[2],r[3]]); best.zs=Zs; best.sep=sep;
  {const sb=bearingVec(l&&l.lat>0?0:180), su=sb[0]*ux+sb[1]*uy, sv=(sb[0]*fi.vx+sb[1]*fi.vy), L=Math.hypot(su,sv)||1; best.shadow=[su/L,sv/L];}
  delete best.rects;
  const aPlan=polyArea(P);
  return Object.assign(best,{bearing:Math.round(fi.bearing*10)/10,fromEdge:fi.fromEdge,snapped:!!fi.snapped,fromRidge:!!fi.fromRidge,areaPlan:aPlan,areaReal:aPlan*k});
}

/* ---- qué lugares se usan cuando se instalan menos paneles de los que entran ----
   Dentro de un conjunto de lugares (un bloque): filas completas desde el centro, por grupos de filas entre pasillos,
   y la fila incompleta en un tramo seguido; el resultado sale ordenado en zigzag. */
function pickIn(lay,pool,P){
  P=Math.max(0,Math.min(pool.length,P|0)); if(!P)return [];
  const rows=new Map(); pool.forEach(i=>{const r=lay.row?lay.row[i]:0; if(!rows.has(r))rows.set(r,[]); rows.get(r).push(i);});
  const keys=[...rows.keys()].sort((a,b)=>a-b), take=new Map();
  if(P>=pool.length)keys.forEach(k=>take.set(k,rows.get(k)));
  else{
    const Na=lay.aisle||0, gOf=k=>Na>0?Math.floor(k/Na):0, groups=new Map();
    keys.forEach(k=>{const g=gOf(k); if(!groups.has(g))groups.set(g,[]); groups.get(g).push(k);});
    const gk=[...groups.keys()].sort((a,b)=>a-b), gmid=(gk[0]+gk[gk.length-1])/2;
    const gorder=gk.slice().sort((a,b)=>Math.abs(a-gmid)-Math.abs(b-gmid)||a-b);
    let left=P;
    for(const g of gorder){
      if(left<=0)break;
      const ks=groups.get(g), kmid=(ks[0]+ks[ks.length-1])/2;
      const near=k=>{const t=[...take.keys()]; return t.length?Math.min(...t.map(x=>Math.abs(x-k))):Math.abs(k-kmid);};
      const order=ks.slice().sort((a,b)=>near(a)-near(b)||Math.abs(a-kmid)-Math.abs(b-kmid)||a-b);
      for(const k of order){if(left<=0)break; const a=rows.get(k); if(a.length<=left){take.set(k,a);left-=a.length;} else {const st=Math.floor((a.length-left)/2); take.set(k,a.slice(st,st+left)); left=0;}}
    }
  }
  const idx=[]; let flip=false;
  for(const k of keys){if(!take.has(k))continue; const a=take.get(k); idx.push(...(flip?a.slice().reverse():a)); flip=!flip;}
  return idx;
}
function blocksOf(lay){const blk=lay.blk||lay.px.map(()=>0), m=new Map(); blk.forEach((b,i)=>{if(!m.has(b))m.set(b,[]); m.get(b).push(i);}); return [...m.keys()].sort((a,b)=>a-b).map(b=>m.get(b));}
/* sin strings: los P lugares, bloque por bloque */
function choosePos(lay,P){
  const key='p'+P; if(lay._pk&&lay._pk.key===key)return lay._pk.idx;
  const bl=blocksOf(lay), N=lay.px.length; P=Math.max(0,Math.min(N,P|0));
  let idx;
  if(bl.length<2)idx=pickIn(lay,bl[0]||[],P);
  else{const all=pickIn(lay,lay.px.map((_,i)=>i),P), blk=lay.blk; idx=[]; bl.forEach((_,b)=>idx.push(...all.filter(i=>blk[i]===b)));}
  lay._pk={key,idx}; return idx;
}
/* ---- cadenas continuas ----
   Criterio de instalador: cada string en una sola fila, aunque tenga que saltar un obstáculo con una extensión;
   la vuelta en U a la fila de al lado, solo si no entra en ninguna fila. Las filas se eligen lejos de los
   obstáculos del techo (sobre todo del lado de su sombra) y, a igualdad, en el centro del techo, donde el viento carga menos. */
function shadeRisk(lay,i){
  const zs=lay.zs; if(!zs||!zs.length||!lay.uv)return 0;
  const r=lay.uv[i], cx=(r[0]+r[2])/2, cy=(r[1]+r[3])/2, sh=lay.shadow||[0,-1]; let pen=0;
  for(const Z of zs){
    let zx=0,zy=0; Z.forEach(q=>{zx+=q[0];zy+=q[1];}); zx/=Z.length; zy/=Z.length;
    const rad=Math.max(...Z.map(q=>Math.hypot(q[0]-zx,q[1]-zy))), dx=cx-zx, dy=cy-zy, dd=Math.hypot(dx,dy)||1e-9;
    const d=Math.max(0,dd-rad), cs=(dx*sh[0]+dy*sh[1])/dd;
    pen+=Math.max(0,1-d/3)*(1+2*Math.max(0,cs));
  }
  return pen;
}
function rowsOf(lay,pool){
  const m=new Map(); pool.forEach(i=>{const r=lay.row?lay.row[i]:0; if(!m.has(r))m.set(r,[]); m.get(r).push(i);});
  const U=i=>lay.uv?lay.uv[i][0]:i;
  return [...m.entries()].sort((a,b)=>a[0]-b[0]).map(([r,ix])=>({r,ix:ix.sort((a,b)=>U(a)-U(b))}));
}
/* salto entre dos lugares seguidos de una cadena: 0 si son vecinos, si no la distancia entre bordes (m) */
function hopOf(lay,a,b){
  if(!lay.uv)return {len:0,u:false};
  const A=lay.uv[a], B=lay.uv[b], sep=(lay.sep||0)+0.05, du=Math.max(0,Math.max(A[0],B[0])-Math.min(A[2],B[2])), dv=Math.max(0,Math.max(A[1],B[1])-Math.min(A[3],B[3]));
  const sameRow=lay.row&&lay.row[a]===lay.row[b];
  if(sameRow)return {len:du>sep?du:0,u:false};
  return {len:Math.hypot(du,dv),u:true};
}
/* vueltas en U que hacen falta para acomodar strings de estos largos en las filas (estimación rápida) */
function uTurnsFor(lay,lens){
  if(!lay||!lay.px||!lay.px.length||!lens.length)return 0;
  if(!lay._caps)lay._caps=rowsOf(lay,lay.px.map((_,i)=>i)).map(r=>r.ix.length);
  const rem=lay._caps.slice(); let u=0;
  for(const L of lens.slice().sort((a,b)=>b-a)){let bi=-1; rem.forEach((v,i)=>{if(v>=L&&(bi<0||v<rem[bi]))bi=i;}); if(bi>=0)rem[bi]-=L; else u++;}
  return u;
}
/* acomoda los strings (largos `lens`, en orden) y `extra` paneles sueltos en un bloque.
   Devuelve, para cada string, sus lugares en el orden de la cadena, y los lugares de los paneles sueltos. */
function chainIn(lay,pool,lens,extra,opt){
  opt=opt||{};
  const rows=rowsOf(lay,pool), nR=rows.length; if(!nR)return {groups:lens.map(()=>[]),extra:[]};
  if(opt.lado==='izq')rows.forEach(R=>R.ix.reverse()); // las vueltas en U del otro lado: se recorre la fila al revés
  const sc=new Map(); pool.forEach(i=>sc.set(i,shadeRisk(lay,i)));
  const mid=(rows[0].r+rows[nR-1].r)/2, r0=rows[0].r, r1=rows[nR-1].r;
  // las filas de mayor índice están del lado del alero (o del frente, en techo plano)
  const rk=R=>opt.desde==='alero'?(r1-R.r)+0.001*R.sh:opt.desde==='cumbrera'?(R.r-r0)+0.001*R.sh:R.sh+0.02*Math.abs(R.r-mid);
  rows.forEach(R=>{R.cap=R.ix.length; R.sh=R.ix.reduce((a,i)=>a+sc.get(i),0)/R.cap; R.rank=rk(R); R.rem=R.cap; R.strs=[]; R.open=false; R.res=null;});
  const groups=lens.map(()=>[]), used=new Set(), pinned=new Set();
  // 0) strings movidos a mano: desde el lugar elegido, a lo largo de la fila; si no alcanza, vuelta en U a la fila vecina
  (opt.pins||[]).forEach((p0,k)=>{
    if(p0==null||p0<0||used.has(p0))return; const L=lens[k], R=rows.find(Q=>Q.ix.includes(p0)); if(!R)return;
    const at=R.ix.indexOf(p0), fwd=R.ix.slice(at).filter(i=>!used.has(i)), bwd=R.ix.slice(0,at+1).reverse().filter(i=>!used.has(i));
    let ch;
    if(fwd.length>=L)ch=fwd.slice(0,L); else if(bwd.length>=L)ch=bwd.slice(0,L);
    else{ch=fwd.slice(); const ri=rows.indexOf(R); for(const Q of [rows[ri+1],rows[ri-1]]){if(!Q||Math.abs(Q.r-R.r)!==1)continue; const back=Q.ix.slice().reverse().filter(i=>!used.has(i)&&!ch.includes(i)); if(ch.length+back.length>=L){ch=ch.concat(back.slice(0,L-ch.length)); break;}}}
    if(ch.length<L)return;
    ch.forEach(i=>{used.add(i); pinned.add(i); const Q=rows.find(X=>X.ix.includes(i)); Q.rem--; Q.open=true;}); groups[k]=ch;
  });
  const uList=[];
  // 1) cada string en una fila donde entre entero: primero una fila ya usada donde entre justo; si no, la mejor fila nueva
  for(const it of lens.map((L,k)=>({L,k})).filter(it=>!groups[it.k].length)){
    let pick=null;
    for(const R of rows)if(R.open&&R.rem>=it.L&&(!pick||R.rem<pick.rem))pick=R;
    if(!pick){
      const adj=R=>rows.some(Q=>Q.open&&Math.abs(Q.r-R.r)===1), any=rows.some(Q=>Q.open);
      for(const R of rows){if(R.open||R.rem<it.L)continue; const v=R.rank+(any&&!adj(R)?0.05:0); if(!pick||v<pick._v){pick=R;pick._v=v;}}
    }
    if(pick){pick.open=true; pick.rem-=it.L; pick.strs.push(it);} else uList.push(it);
  }
  // 2) los que no entran en ninguna fila: vuelta en U por el extremo derecho de dos filas vecinas
  const snakeList=[];
  for(const it of uList){
    let best=null;
    for(let j=0;j<nR-1;j++){const A=rows[j],B=rows[j+1]; if(B.r-A.r!==1||A.res||B.res||A.rem<1||B.rem<1||A.rem+B.rem<it.L)continue;
      const v=A.rank+B.rank; if(!best||v<best.v)best={A,B,v};}
    if(!best){snakeList.push(it);continue;}
    const {A,B}=best; let na=Math.min(A.rem,it.L-1), nb=it.L-na; if(nb>B.rem){nb=B.rem; na=it.L-nb;}
    A.rem-=na; B.rem-=nb; A.res={k:it.k,n:na,first:true}; B.res={k:it.k,n:nb,first:false}; A.open=B.open=true;
  }
  // 3) en cada fila: tramos seguidos para cada string, con la menor cantidad de saltos y lejos de los obstáculos
  for(const R of rows){
    const fr0=R.ix.filter(i=>!pinned.has(i)), nres=R.res?R.res.n:0, p=fr0.slice(0,fr0.length-nres);
    if(R.res){const seg=fr0.slice(fr0.length-nres); seg.forEach(i=>used.add(i)); R.res.seg=seg;}
    if(!R.strs.length)continue;
    // un string no puede pasar por encima de otro movido a mano
    const bar=j=>{const a=R.ix.indexOf(p[j-1]), b=R.ix.indexOf(p[j]); for(let x=Math.min(a,b)+1;x<Math.max(a,b);x++)if(pinned.has(R.ix[x]))return true; return false;};
    const c=p.length, k=R.strs.length, jmp=[0];
    for(let j=1;j<c;j++)jmp.push(jmp[j-1]+(bar(j)?1000:hopOf(lay,p[j-1],p[j]).len>0?1:0));
    const sP=[0]; for(let j=0;j<c;j++)sP.push(sP[j]+sc.get(p[j]));
    const INF=1e18, f=Array.from({length:c+1},()=>new Array(k+1).fill(INF)), from=Array.from({length:c+1},()=>new Array(k+1).fill(null)); f[0][0]=0;
    for(let i=0;i<c;i++)for(let t=0;t<=k;t++){
      const v=f[i][t]; if(v>=INF)continue;
      const sk=v+(t===0?0.001:t<k?0.01:0); if(sk<f[i+1][t]){f[i+1][t]=sk;from[i+1][t]=[i,t,false];}
      if(t<k){const L=R.strs[t].L, e=i+L; if(e<=c){const cost=v+(jmp[e-1]-jmp[i])+0.5*(sP[e]-sP[i]); if(cost<f[e][t+1]){f[e][t+1]=cost;from[e][t+1]=[i,t,true];}}}
    }
    if(f[c][k]>=INF){snakeList.push(...R.strs); continue;}
    let i=c,t=k;
    while(i>0){const fr=from[i][t]; if(fr[2]){const st=R.strs[fr[1]]; for(let j=fr[0];j<i;j++){groups[st.k].push(p[j]); used.add(p[j]);}} i=fr[0]; t=fr[1];}
  }
  // cadenas con vuelta en U: la primera fila hacia el extremo, la segunda de vuelta desde el extremo
  for(const R of rows){if(!R.res||!R.res.first)continue; const B=rows.find(Q=>Q.res&&!Q.res.first&&Q.res.k===R.res.k); groups[R.res.k]=[...R.res.seg,...(B?B.res.seg.slice().reverse():[])];}
  // 4) strings más largos que dos filas: zigzag por un grupo de filas libres seguidas (el de menos sombra), o por lo que quede
  if(snakeList.length){
    snakeList.sort((x,y)=>x.k-y.k);
    const need=snakeList.reduce((a,it)=>a+it.L,0), free=rows.filter(R=>!R.strs.length&&!R.res);
    let best=null;
    for(let a=0;a<free.length;a++){let cap=0,rk=0;
      for(let b=a;b<free.length;b++){if(b>a&&free[b].r-free[b-1].r!==1)break; cap+=free[b].cap; rk+=free[b].rank;
        if(cap>=need){const v=rk/(b-a+1); if(!best||v<best.v)best={a,b,v}; break;}}}
    const snake=list=>{const z=[]; list.forEach((R,t)=>{const l=R.ix.filter(i=>!used.has(i)); z.push(...(t%2?l.reverse():l));}); return z;};
    let z=best?snake(free.slice(best.a,best.b+1)):[];
    if(z.length<need)z=snake(rows.filter(R=>R.ix.some(i=>!used.has(i))));
    let q=0; for(const it of snakeList){const ch=z.slice(q,q+it.L); q+=it.L; ch.forEach(i=>used.add(i)); groups[it.k]=ch;}
  }
  // 5) paneles sueltos: en los lugares libres con menos sombra
  const ex=pool.filter(i=>!used.has(i)).sort((a,b)=>sc.get(a)-sc.get(b)).slice(0,Math.max(0,extra|0));
  return {groups,extra:ex};
}
/* recorrido de cada string: saltos con extensión y vueltas en U */
function chainInfo(lay,ch){
  const hops=[]; for(let j=1;j<ch.length;j++){const h=hopOf(lay,ch[j-1],ch[j]); if(h.len>0||h.u)hops.push(h);}
  return {saltos:hops.filter(h=>!h.u).map(h=>h.len), us:hops.filter(h=>h.u).map(h=>h.len)};
}
/* colores por entrada MPPT; los strings de una misma entrada alternan dos tonos */
const MP_COL=['#1f5fa8','#c2671b','#23875a','#8a3fb8','#b03a48','#12808c','#7d6b12','#4d5b66'];
function mpCol(i,alt){const h=MP_COL[i%MP_COL.length]; if(!alt)return h; const n=parseInt(h.slice(1),16),mix=c=>Math.round(c+(255-c)*0.28); return `rgb(${mix(n>>16&255)},${mix(n>>8&255)},${mix(n&255)})`;}
/* número de cada string en todo el proyecto: S1, S2… en el orden de las entradas MPPT */
function stringNums(st){
  const map=new Map(); let k=0;
  for(const m of st.mppts){let j=0; for(const q of m.parts){for(let t=0;t<q.strs;t++){k++; map.set(m.idx+'|'+q.id+'|'+t,{num:k,j});} }}
  return map;
}
/* para cada superficie: lugares usados en orden, el color de cada panel y su string.
   Cada MPPT va entero a un bloque si entra; si no, sus strings se reparten enteros entre bloques. */
function panelPaint(st){
  const out=new Map(); if(!st)return out;
  const nums=st.mppts&&st.mppts.length?stringNums(st):new Map();
  for(const r of st.sups){
    const s=S.sup.find(x=>x.id===r.id); if(!s||!s.poly||s.poly.length<3)continue;
    const lay=layoutPoly(s); if(!lay||lay.err||!lay.px)continue;
    if(!(r.mppts&&r.mppts.length)){const idx=choosePos(lay,r.P); out.set(r.id,{idx,col:new Array(idx.length).fill(null),lay}); continue;}
    const key=JSON.stringify([r.P,r.used,r.mppts.map(m=>[m.idx,m.strs,m.n]),s.cad||null]);
    if(lay._pp&&lay._pp.key===key){out.set(r.id,lay._pp.val);continue;}
    // cadenas por fila completa: un string puede cruzar un pasillo o un obstáculo con una extensión (salto)
    const strs=[]; r.mppts.slice().sort((a,b)=>a.idx-b.idx).forEach(m=>{for(let j=0;j<m.strs;j++)strs.push({m,j});});
    const extra=Math.max(0,r.P-r.used), idx=[], col=[], chains=[];
    const cad=s.cad||{}, pins=strs.map(g=>{const q=cad.pins&&cad.pins[g.m.idx+'|'+g.j]; if(!q)return -1; return lay.px.findIndex(P=>pip(q,P));});
    const got=chainIn(lay,lay.px.map((_,i)=>i),strs.map(g=>g.m.n),Math.min(extra,Math.max(0,lay.px.length-r.used)),{desde:cad.desde,lado:cad.lado,pins});
    strs.forEach((g,k)=>{const sn=nums.get(g.m.idx+'|'+r.id+'|'+g.j), ch=got.groups[k]||[], key=g.m.idx+'|'+g.j;
      ch.forEach(i=>{idx.push(i); col.push({c:mpCol(g.m.idx,g.j%2===1),mp:g.m.mp||g.m,sn:sn?sn.num:null,key});});
      chains.push(Object.assign({sn:sn?sn.num:null,mp:g.m.mp||g.m,n:g.m.n,ix:ch,key,pin:pins[k]>=0},chainInfo(lay,ch)));});
    got.extra.forEach(i=>{idx.push(i); col.push(null);});
    const val={idx,col,lay,chains}; lay._pp={key,val}; out.set(r.id,val);
  }
  return out;
}
/* rótulos S1, S2… en el centro de cada string */
function drawStringLabels(c,T,paint,fs){
  c.font=`700 ${fs}px Barlow,sans-serif`; c.textAlign='center'; c.textBaseline='middle';
  for(const [,p] of paint){
    const g=new Map(); p.col.forEach((k,t)=>{if(!k||!k.sn)return; const r=p.lay.px[p.idx[t]]; const cx=(r[0][0]+r[2][0])/2, cy=(r[0][1]+r[2][1])/2; if(!g.has(k.sn))g.set(k.sn,[]); g.get(k.sn).push([cx,cy]);});
    for(const [sn,pts] of g){
      const mx=pts.reduce((a,q)=>a+q[0],0)/pts.length, my=pts.reduce((a,q)=>a+q[1],0)/pts.length;
      const best=pts.reduce((a,q)=>Math.hypot(q[0]-mx,q[1]-my)<Math.hypot(a[0]-mx,a[1]-my)?q:a,pts[0]), q=T(best), t='S'+sn, w=c.measureText(t).width+8;
      c.fillStyle='rgba(255,255,255,.92)'; c.fillRect(q[0]-w/2,q[1]-fs*0.65,w,fs*1.3); c.fillStyle='#1d2a33'; c.fillText(t,q[0],q[1]+0.5);
    }
  }
}

/* recorrido de cada cadena: línea fina por el centro de los paneles; los saltos con extensión y las vueltas en U, punteados */
function drawChains(c,T,paint,lw){
  c.save(); c.lineCap='round'; c.lineJoin='round';
  for(const [,p] of paint){
    if(!p.chains)continue;
    for(const ch of p.chains){
      const ix=ch.ix; if(!ix||ix.length<2)continue;
      const ctr=i=>{const r=p.lay.px[i]; return T([(r[0][0]+r[2][0])/2,(r[0][1]+r[2][1])/2]);};
      for(let j=1;j<ix.length;j++){
        const a=ctr(ix[j-1]), b=ctr(ix[j]), h=hopOf(p.lay,ix[j-1],ix[j]), hop=h.len>0||h.u;
        c.beginPath(); c.moveTo(a[0],a[1]); c.lineTo(b[0],b[1]);
        c.setLineDash(hop?[lw*3,lw*2.2]:[]); c.lineWidth=hop?lw*1.5:lw; c.strokeStyle=hop?'rgba(176,34,28,.95)':'rgba(255,255,255,.85)'; c.stroke();
      }
      const a=ctr(ix[0]), z=ctr(ix[ix.length-1]); c.setLineDash([]);
      [[a,'#ffffff'],[z,'#1d2a33']].forEach(([q,f])=>{c.beginPath(); c.arc(q[0],q[1],lw*2.2,0,Math.PI*2); c.fillStyle=f; c.fill(); c.lineWidth=lw*0.8; c.strokeStyle='#1d2a33'; c.stroke();});
    }
  }
  c.restore();
}

/* ---- lienzo ---- */
const cv={el:null,ctx:null,k:1,x:0,y:0,W:0,H:0,mode:'',sel:null,tmp:[],pts:[],hover:null,ptrs:new Map(),drag:null,pinch:null,fitted:false};
function selSup(){let s=S.sup.find(x=>x.id===cv.sel); if(!s){s=S.sup[0]; cv.sel=s?s.id:null;} return s;}
const toS=p=>[cv.x+p[0]*cv.k,cv.y+p[1]*cv.k];
const toI=(sx,sy)=>[(sx-cv.x)/cv.k,(sy-cv.y)/cv.k];
function cvInit(){
  cv.el=$('#cv'); cv.ctx=cv.el.getContext('2d'); const el=cv.el;
  el.addEventListener('pointerdown',cvDown); el.addEventListener('pointermove',cvMove);
  el.addEventListener('pointerup',cvUp); el.addEventListener('pointercancel',cvUp);
  el.addEventListener('pointerleave',()=>{cv.hover=null;cvDraw();});
  el.addEventListener('wheel',e=>{if(!imgReady())return;e.preventDefault();const p=cvPos(e);cvZoomAt(p[0],p[1],Math.exp(-e.deltaY*0.0015));},{passive:false});
  el.addEventListener('dblclick',()=>{if((cv.mode==='dibujar'||cv.mode==='zona')&&cv.tmp.length>=3)cvClose();});
  if(window.ResizeObserver)new ResizeObserver(cvResize).observe(el);
  window.addEventListener('resize',cvResize);
}
function cvResize(){
  const el=cv.el; if(!el)return; const r=el.getBoundingClientRect(); if(!r.width||!r.height)return;
  const dpr=window.devicePixelRatio||1, W=Math.round(r.width), H=Math.round(r.height);
  if(W===cv.W&&H===cv.H)return;
  cv.W=W; cv.H=H; el.width=Math.round(W*dpr); el.height=Math.round(H*dpr); cv.ctx.setTransform(dpr,0,0,dpr,0,0);
  if(!cv.fitted)cvFit(); cvDraw();
}
function cvFit(){if(!imgReady()||!cv.W)return; const k=Math.min(cv.W/S.plano.w,cv.H/S.plano.h)*0.98; cv.k=k; cv.x=(cv.W-S.plano.w*k)/2; cv.y=(cv.H-S.plano.h*k)/2; cv.fitted=true;}
function cvZoomAt(sx,sy,f){const k2=Math.max(0.01,Math.min(60,cv.k*f)); const ix=(sx-cv.x)/cv.k, iy=(sy-cv.y)/cv.k; cv.k=k2; cv.x=sx-ix*k2; cv.y=sy-iy*k2; cvDraw();}
function cvPos(e){const r=cv.el.getBoundingClientRect();return [e.clientX-r.left,e.clientY-r.top];}
function cvDown(e){
  if(!imgReady())return; try{cv.el.setPointerCapture(e.pointerId);}catch(_){}
  const p=cvPos(e); cv.ptrs.set(e.pointerId,p);
  if(cv.ptrs.size===2){const [a,b]=[...cv.ptrs.values()]; cv.pinch={d:Math.hypot(a[0]-b[0],a[1]-b[1])||1,k:cv.k,cx:(a[0]+b[0])/2,cy:(a[1]+b[1])/2}; cv.drag=null; return;}
  let vtx=null; const s=selSup();
  if(s&&s.poly&&!cv.mode)s.poly.forEach((q,i)=>{const sp=toS(q); if(Math.hypot(sp[0]-p[0],sp[1]-p[1])<10)vtx=i;});
  cv.drag={sx:p[0],sy:p[1],x0:cv.x,y0:cv.y,moved:false,vtx};
}
function cvMove(e){
  const p=cvPos(e); if(cv.ptrs.has(e.pointerId))cv.ptrs.set(e.pointerId,p);
  if(cv.pinch&&cv.ptrs.size===2){const [a,b]=[...cv.ptrs.values()]; const f=Math.hypot(a[0]-b[0],a[1]-b[1])/cv.pinch.d; cvZoomAt(cv.pinch.cx,cv.pinch.cy,Math.max(0.01,Math.min(60,cv.pinch.k*f))/cv.k); return;}
  const dr=cv.drag;
  if(dr){const dx=p[0]-dr.sx, dy=p[1]-dr.sy; if(!dr.moved&&Math.hypot(dx,dy)>4)dr.moved=true;
    if(dr.moved){if(dr.vtx!=null){selSup().poly[dr.vtx]=toI(p[0],p[1]);} else {cv.x=dr.x0+dx;cv.y=dr.y0+dy;} cvDraw(); return;}}
  cv.hover=p; if(cv.mode)cvDraw();
}
function cvUp(e){
  const p=cvPos(e); cv.ptrs.delete(e.pointerId);
  if(cv.pinch){if(cv.ptrs.size<2)cv.pinch=null; cv.drag=null; return;}
  const dr=cv.drag; cv.drag=null; if(!dr)return;
  if(dr.moved){if(dr.vtx!=null)commit(false); return;}
  cvClick(p);
}
/* qué string y qué lugar hay bajo un punto de la imagen */
function cvPanelAt(ip){
  const paint=panelPaint(designStrings());
  for(const [id,p] of paint){const t=p.idx.findIndex(i=>pip(ip,p.lay.px[i])); if(t>=0)return {sup:id,pos:p.idx[t],col:p.col[t],lay:p.lay};}
  for(const s of S.sup){const lay=s.poly&&s.poly.length>=3?layoutPoly(s):null; if(!lay||lay.err||!lay.px)continue; const i=lay.px.findIndex(P=>pip(ip,P)); if(i>=0)return {sup:s.id,pos:i,col:null,lay};}
  return null;
}
function cvClick(p){
  const ip=toI(p[0],p[1]), s=selSup();
  if(cv.mode==='bloq'){
    for(const x of S.sup){const lay=x.poly&&x.poly.length>=3?layoutPoly(x):null; if(!lay||!lay.blocked)continue;
      const b=lay.blocked.find(P=>pip(ip,P)); if(b){x.bloq=(x.bloq||[]).filter(q=>!pip(q,b)); commit(true); cvUI(); toast('Lugar habilitado otra vez.'); return;}}
    const h=cvPanelAt(ip); if(!h){toast('Tocá un lugar de panel dentro de una superficie.'); return;}
    const x=S.sup.find(q=>q.id===h.sup), P=h.lay.px[h.pos]; x.bloq=(x.bloq||[]).concat([[Math.round((P[0][0]+P[2][0])/2*10)/10,Math.round((P[0][1]+P[2][1])/2*10)/10]]);
    commit(true); cvUI(); toast('Lugar bloqueado: queda libre. Tocalo de nuevo para habilitarlo.'); return;
  }
  if(cv.mode==='mover'){
    const h=cvPanelAt(ip);
    if(!cv.mov){if(!h||!h.col||!h.col.key){toast('Tocá un panel del string que querés mover.'); return;} cv.mov={sup:h.sup,key:h.col.key,sn:h.col.sn}; cvUI(); return;}
    if(!h){toast('Tocá un lugar de panel.'); return;}
    if(h.sup!==cv.mov.sup){toast('Ese lugar es de otra superficie: cada string queda en su superficie.'); return;}
    const x=S.sup.find(q=>q.id===h.sup), P=h.lay.px[h.pos]; x.cad=Object.assign({},x.cad||{}); x.cad.pins=Object.assign({},x.cad.pins||{});
    x.cad.pins[cv.mov.key]=[Math.round((P[0][0]+P[2][0])/2*10)/10,Math.round((P[0][1]+P[2][1])/2*10)/10];
    const sn=cv.mov.sn; cv.mov=null; commit(true); cvUI(); toast(`S${sn} empieza en el lugar elegido; los demás strings se reacomodan.`); return;
  }
  if(cv.mode==='escala'){cv.pts.push(ip); if(cv.pts.length===2){cv.mode='escala-m'; const f=$('#escForm'); f.style.display='flex'; const e=S.plano.esc; $('#escM').value=e&&e.m?fmtIn(e.m):''; setTimeout(()=>$('#escM').focus(),0);} cvUI(); return;}
  if(cv.mode==='norte'){cv.pts.push(ip); if(cv.pts.length===2){const a=cv.pts[0],b=cv.pts[1]; let th=deg(Math.atan2(b[0]-a[0],-(b[1]-a[1]))); th=((th%360)+360)%360; S.plano.norte=Math.round(th*10)/10; cv.pts=[]; cv.mode=''; bindStatic(); commit(false); toast(`Norte de la imagen: ${fmt(S.plano.norte,1)}°.`);} cvUI(); return;}
  if(cv.mode==='dibujar'||cv.mode==='zona'){
    if(cv.tmp.length>=3){const f=toS(cv.tmp[0]); if(Math.hypot(f[0]-p[0],f[1]-p[1])<11){cvClose();return;}}
    if(cv.tmp.length){const l=toS(cv.tmp[cv.tmp.length-1]); if(Math.hypot(l[0]-p[0],l[1]-p[1])<5)return;}
    cv.tmp.push(ip); cvUI(); return;
  }
  if(cv.mode==='borde'){
    if(!s||!s.poly){cv.mode='';cvUI();return;}
    let bi=null,bd=14;
    for(let i=0;i<s.poly.length;i++){const a=toS(s.poly[i]),b=toS(s.poly[(i+1)%s.poly.length]); const d=distSeg(p,a,b); if(d<bd){bd=d;bi=i;}}
    if(bi==null){toast('Hacé clic más cerca de un borde de la superficie.');return;}
    if(s.montaje!=='plano'&&s.dir){toast('Esta agua ya está orientada por la cumbrera: las filas van paralelas a ella.'); cv.mode=''; cvUI(); return;}
    s.edge=bi; s.dir=null; s.ridge=null; cv.mode='';
    const lay=layoutPoly(s); if(lay&&!lay.err&&lay.fromEdge){s.orient=deg360(lay.bearing); toast(`Orientación de «${s.nombre||'superficie'}»: ${cardName(s.orient)}.`);}
    commit(true); cvUI(); return;
  }
  if(cv.mode==='cumbrera'){
    if(!s||!s.poly){cv.mode='';cvUI();return;}
    cv.pts.push(snapPoly(p,s.poly)); if(cv.pts.length<2){cvUI();return;}
    const [a,b]=cv.pts; cv.pts=[]; cv.mode='';
    if(Math.hypot(b[0]-a[0],b[1]-a[1])<2){toast('Marcá los dos extremos de la cumbrera, separados.');cvUI();return;}
    splitRidge(s,a,b); cvUI(); return;
  }
  // sin modo: elegir un obstáculo o una superficie tocando dentro
  const zh=(S.plano.zonas||[]).find(z=>z.poly&&pip(ip,z.poly));
  if(zh){cv.zsel=cv.zsel===zh.id?null:zh.id; cvUI(); return;}
  if(cv.zsel){cv.zsel=null; cvUI();}
  const hit=S.sup.find(x=>x.poly&&x.poly.length>=3&&pip(ip,x.poly)); if(hit&&hit.id!==cv.sel){cv.sel=hit.id; $('#cvSup').value=hit.id; cvUI();}
}
function distSeg(p,a,b){const dx=b[0]-a[0],dy=b[1]-a[1],L=dx*dx+dy*dy; let t=L?((p[0]-a[0])*dx+(p[1]-a[1])*dy)/L:0; t=Math.max(0,Math.min(1,t)); return Math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy);}
function cvClose(){
  if(cv.mode==='zona'){
    if(cv.tmp.length<3)return;
    if(!S.plano.zonas)S.plano.zonas=[];
    S.plano.zonas.push({id:uid(),poly:cv.tmp.map(p=>[Math.round(p[0]*10)/10,Math.round(p[1]*10)/10])}); cv.tmp=[];
    commit(true); cvUI(); toast(`Obstáculo marcado: los paneles dejan ${fmt(num(S.crit.despeje)??50)} cm libres alrededor. Podés marcar otro o tocar «Cancelar».`); return;
  }
  const s=selSup(); if(!s||cv.tmp.length<3)return;
  s.poly=cv.tmp.map(p=>[Math.round(p[0]*10)/10,Math.round(p[1]*10)/10]); s.edge=null; s.dir=null; s.ridge=null; cv.tmp=[];
  cv.mode=s.montaje==='plano'?'':'borde';
  commit(true); cvUI();
  toast(s.montaje==='plano'?'Superficie dibujada.':'Superficie dibujada. Si el techo es de un agua, hacé clic en el alero; si es a dos aguas, marcá la cumbrera.');
}
/* acerca el clic a un vértice o a un borde de la superficie (12 px en pantalla) */
function snapPoly(p,poly){
  let best=null,bd=12;
  poly.forEach(q=>{const sp=toS(q),d=Math.hypot(sp[0]-p[0],sp[1]-p[1]); if(d<bd){bd=d;best=q.slice();}});
  if(best)return best;
  for(let i=0;i<poly.length;i++){const a=toS(poly[i]),b=toS(poly[(i+1)%poly.length]),dx=b[0]-a[0],dy=b[1]-a[1],L=dx*dx+dy*dy; if(!L)continue;
    const t=Math.max(0,Math.min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/L)), x=a[0]+t*dx, y=a[1]+t*dy, d=Math.hypot(x-p[0],y-p[1]);
    if(d<bd){bd=d;best=toI(x,y);}}
  return best||toI(p[0],p[1]);
}
/* corta un polígono con la recta a-b y se queda con el lado sg */
function clipHalf(P,a,b,sg){
  const side=p=>sg*((b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])), out=[];
  for(let i=0;i<P.length;i++){const c=P[i],n=P[(i+1)%P.length],sc=side(c),sn=side(n);
    if(sc>=0)out.push(c);
    if((sc>0&&sn<0)||(sc<0&&sn>0)){const t=sc/(sc-sn); out.push([c[0]+(n[0]-c[0])*t,c[1]+(n[1]-c[1])*t]);}}
  const q=[]; for(const p of out){const r=[Math.round(p[0]*10)/10,Math.round(p[1]*10)/10]; const l=q[q.length-1]; if(!l||Math.hypot(l[0]-r[0],l[1]-r[1])>0.3)q.push(r);}
  if(q.length>2&&Math.hypot(q[0][0]-q[q.length-1][0],q[0][1]-q[q.length-1][1])<=0.3)q.pop();
  return q;
}
function cardShort(b){const v=((b%360)+360)%360; let best=CARD[0],bd=999; for(const c of CARD){const d=angDiff(v,c[1]); if(d<bd){bd=d;best=c;}} return best[0].toLowerCase();}
/* techo a dos aguas: divide la superficie por la cumbrera en dos superficies con su propia orientación */
function splitRidge(s,a,b){
  const P=s.poly, A=polyArea(P), H=[clipHalf(P,a,b,1),clipHalf(P,a,b,-1)];
  if(H.some(h=>h.length<3||polyArea(h)<A*0.03)){toast('La cumbrera tiene que cruzar la superficie de lado a lado.');return false;}
  const ex=b[0]-a[0], ey=b[1]-a[1], L=Math.hypot(ex,ey);
  const onLine=p=>Math.abs(ex*(p[1]-a[1])-ey*(p[0]-a[0]))/L<1, tOf=p=>((p[0]-a[0])*ex+(p[1]-a[1])*ey)/L;
  const halves=H.map(h=>{const c=centroid(h); let nx=-ey/L, ny=ex/L; if((c[0]-a[0])*nx+(c[1]-a[1])*ny<0){nx=-nx;ny=-ny;}
    const on=h.filter(onLine).sort((p,q)=>tOf(p)-tOf(q)), ridge=on.length>=2?[on[0],on[on.length-1]]:[a,b];
    return {poly:h,dir:[Math.round(nx*1e4)/1e4,Math.round(ny*1e4)/1e4],bearing:vecBearing(nx,ny),ridge};});
  const l=loc(), want=l&&l.lat>0?180:0;
  halves.sort((x,y)=>angDiff(x.bearing,want)-angDiff(y.bearing,want));
  const base=(s.nombre||'Techo').replace(/\s*·\s*agua\s.*$/i,'');
  const [h1,h2]=halves;
  Object.assign(s,{poly:h1.poly,dir:h1.dir,ridge:h1.ridge,edge:null,orient:deg360(h1.bearing),nombre:`${base} · agua ${cardShort(h1.bearing)}`,paneles:''});
  const n={id:uid(),nombre:`${base} · agua ${cardShort(h2.bearing)}`,montaje:s.montaje,incl:s.incl,orient:deg360(h2.bearing),paneles:'',L:'',W:'',disp:s.disp,nStr:'',poly:h2.poly,edge:null,dir:h2.dir,ridge:h2.ridge};
  S.sup.splice(S.sup.indexOf(s)+1,0,n);
  commit(true);
  toast(`Techo a dos aguas: «${s.nombre}» y «${n.nombre}», cada una con su orientación y sus propios strings.`);
  return true;
}
function cvSetMode(m){
  if(!imgReady()){toast('Primero elegí una imagen o un plano.');return;}
  const s=selSup();
  if((m==='dibujar'||m==='borde'||m==='cumbrera')&&!s)return;
  if((m==='borde'||m==='cumbrera')&&!(s.poly&&s.poly.length>=3)){toast('Primero dibujá la superficie.');return;}
  if(m==='cumbrera'&&s.montaje==='plano'){toast('La cumbrera es para techos inclinados: elegí «Techo inclinado» en el montaje de la superficie.');return;}
  if(m==='dibujar'&&s.poly&&s.poly.length){ s.poly=null; s.edge=null; commit(false); }
  cv.mode=cv.mode===m?'':m; cv.pts=[]; cv.tmp=[]; cv.mov=null; $('#escForm').style.display='none'; cvUI();
}
function cvUI(){
  $$('[data-cvmode]').forEach(b=>b.classList.toggle('on',cv.mode===b.dataset.cvmode||(cv.mode==='escala-m'&&b.dataset.cvmode==='escala')));
  const s=selSup(), nm=s?`«${esc(s.nombre||'Superficie')}»`:'', m=mpp();
  const msg={
    'escala':'Hacé clic en los dos extremos de una distancia conocida: la barra de escala de Google Maps, una medida tomada con la regla de Google Earth o una cota del plano.',
    'escala-m':'Escribí la distancia real entre los dos puntos.',
    'norte':'Hacé clic en la cola y después en la punta de la flecha de norte del plano.',
    'dibujar':`Hacé clic en cada esquina de ${nm}. Para cerrar, clic en el primer punto o doble clic. Arrastrá para mover la imagen.`,
    'borde':s&&s.montaje==='plano'?`Hacé clic en el borde de ${nm} con el que se alinean las filas.`:`Si el techo es de un agua, hacé clic en el alero de ${nm}, el borde más bajo del faldón: los paneles miran hacia ese lado. Si es a dos aguas, marcá la cumbrera.`,
    'zona':`Hacé clic en las esquinas del obstáculo (tanque, equipo de aire, claraboya, chimenea) y cerralo en el primer punto o con doble clic. Los paneles dejan ${fmt(num(S.crit.despeje)??50)} cm libres alrededor.`,
    'bloq':'Tocá los lugares de panel que tienen que quedar libres (una canaleta, una zona débil, un paso). Tocá uno bloqueado para habilitarlo de nuevo.',
    'mover':cv.mov?`S${cv.mov.sn} elegido: tocá el panel donde tiene que empezar. Sigue a lo largo de la fila y, si no alcanza, dobla en U a la fila de al lado.`:'Tocá un panel del string que querés mover (con zoom se ven los números S1, S2…).',
    'cumbrera':`Hacé clic en los dos extremos de la cumbrera de ${nm}, la línea donde se juntan las dos aguas. Cada agua queda como una superficie aparte, con su orientación y sus propios strings.`
  }[cv.mode];
  let h;
  if(msg)h=`<b>${msg}</b> <button class="btn sec sm" id="bCvCancel">Cancelar</button>${(cv.mode==='dibujar'||cv.mode==='zona')&&cv.tmp.length?' <button class="btn sec sm" id="bCvUndo">Borrar último punto</button>':''}${(cv.mode==='dibujar'||cv.mode==='zona')&&cv.tmp.length>=3?' <button class="btn sm" id="bCvClose">Cerrar figura</button>':''}${cv.mode==='borde'&&s&&s.montaje!=='plano'?' <button class="btn sm" data-cvmode="cumbrera">Es a dos aguas: marcar la cumbrera</button>':''}`;
  else if(!imgReady())h='<span class="hint">Sin imagen todavía. También podés cargar las medidas a mano en cada superficie.</span>';
  else{
    const n=S.sup.filter(x=>x.poly&&x.poly.length>=3).length, nz=(S.plano.zonas||[]).length;
    if(cv.zsel&&S.plano.zonas.some(z=>z.id===cv.zsel)){$('#cvMsg').innerHTML=`<b>Obstáculo seleccionado.</b> <button class="btn del sm" id="bZoneDel">Borrar obstáculo</button> <button class="btn sec sm" id="bZoneOff">Listo</button>`; cvDraw(); return;}
    h=`${nz?`${nz} obstáculo${nz>1?'s':''} en el techo (tocá uno para borrarlo) · `:''}${esc(S.plano.nombre||'Imagen')} · ${m?`escala 1 m = ${fmt(1/m,1)} px`:'<span class="pill av">Falta marcar la escala</span>'} · norte ${fmt(num(S.plano.norte)||0)}° · ${n} superficie${n!==1?'s':''} dibujada${n!==1?'s':''}. <span class="hint">Arrastrá los vértices para ajustarlos; zoom con la rueda del mouse o los botones.</span>`;
  }
  $('#cvMsg').innerHTML=h; cvDraw();
}
function hexA(h,a){const n=parseInt(h.slice(1),16);return `rgba(${n>>16&255},${n>>8&255},${n&255},${a})`;}
function arrow(c,x0,y0,x1,y1,col,lw){c.strokeStyle=col;c.fillStyle=col;c.lineWidth=lw||3;c.beginPath();c.moveTo(x0,y0);c.lineTo(x1,y1);c.stroke();const a=Math.atan2(y1-y0,x1-x0),L=9+(lw||3);c.beginPath();c.moveTo(x1,y1);c.lineTo(x1-L*Math.cos(a-0.45),y1-L*Math.sin(a-0.45));c.lineTo(x1-L*Math.cos(a+0.45),y1-L*Math.sin(a+0.45));c.closePath();c.fill();}
function tag(c,x,y,t,col,fs){c.font=`600 ${fs||12}px Barlow,sans-serif`;const w=c.measureText(t).width+12,h=(fs||12)+8;c.fillStyle='rgba(20,28,34,.78)';c.fillRect(x-w/2,y-h/2,w,h);c.fillStyle='#fff';c.textAlign='center';c.textBaseline='middle';c.fillText(t,x,y+0.5);c.fillStyle=col;c.fillRect(x-w/2,y-h/2,3,h);}
function drawNorth(c,x,y,r){const N=num(S.plano.norte)||0, a=rad(N); c.save(); c.translate(x,y); c.fillStyle='rgba(255,255,255,.88)'; c.beginPath(); c.arc(0,0,r,0,7); c.fill(); c.rotate(a); c.fillStyle='#a12622'; c.beginPath(); c.moveTo(0,-r*0.78); c.lineTo(r*0.32,r*0.1); c.lineTo(-r*0.32,r*0.1); c.closePath(); c.fill(); c.fillStyle='#55616b'; c.beginPath(); c.moveTo(0,r*0.62); c.lineTo(r*0.32,r*0.1); c.lineTo(-r*0.32,r*0.1); c.closePath(); c.fill(); c.restore(); c.font=`700 ${Math.round(r*0.55)}px Barlow,sans-serif`; c.fillStyle='#1d2a33'; c.textAlign='center'; c.textBaseline='middle'; const tx=x+Math.sin(a)*(r+9), ty=y-Math.cos(a)*(r+9); c.fillText('N',tx,ty);}
function drawOverlay(c,T,o){
  const st=o.st||designStrings(), paint=panelPaint(st);
  S.sup.forEach((s,i)=>{
    if(!s.poly||s.poly.length<2)return;
    const col=PAL[i%PAL.length], isSel=o.ui&&s.id===cv.sel, lay=s.poly.length>=3?layoutPoly(s):null;
    c.beginPath(); s.poly.forEach((p,j)=>{const q=T(p); j?c.lineTo(q[0],q[1]):c.moveTo(q[0],q[1]);}); c.closePath();
    c.fillStyle=hexA(col,isSel?0.18:0.1); c.fill(); c.lineWidth=isSel?2.5:2; c.strokeStyle=col; c.stroke();
    const pp=paint.get(s.id), r=st.sups.find(x=>x.id===s.id);
    if(lay&&!lay.err&&lay.px){
      const path=rc=>{c.beginPath();rc.forEach((p,j)=>{const q=T(p);j?c.lineTo(q[0],q[1]):c.moveTo(q[0],q[1]);});c.closePath();};
      const used=new Set(pp?pp.idx:[]);
      if(o.ui){c.setLineDash([3,3]);c.lineWidth=1;c.strokeStyle='rgba(255,255,255,.5)';lay.px.forEach((rc,j)=>{if(!used.has(j)){path(rc);c.stroke();}});c.setLineDash([]);}
      c.lineWidth=o.pl||1; c.strokeStyle='rgba(255,255,255,.92)';
      (pp?pp.idx:[]).forEach((j,t)=>{const k=pp.col[t]; c.fillStyle=k?k.c:(r&&r.n>0?'rgba(161,38,34,.8)':'rgba(14,34,60,.9)'); path(lay.px[j]); c.fill(); c.stroke();});
      if(o.ui&&cv.mov&&cv.mov.sup===s.id&&pp){c.lineWidth=3; c.strokeStyle='#f2a900'; pp.idx.forEach((j,t)=>{const k=pp.col[t]; if(k&&k.key===cv.mov.key){path(lay.px[j]); c.stroke();}});}
    }
    if(lay&&!lay.err&&lay.blocked&&lay.blocked.length&&(o.ui||o.labels)){
      lay.blocked.forEach(rc=>{const q=rc.map(T); c.beginPath(); q.forEach((p,j)=>j?c.lineTo(p[0],p[1]):c.moveTo(p[0],p[1])); c.closePath(); c.fillStyle='rgba(40,40,40,.35)'; c.fill();
        c.lineWidth=1.6; c.strokeStyle='rgba(255,255,255,.9)'; c.beginPath(); c.moveTo(q[0][0],q[0][1]); c.lineTo(q[2][0],q[2][1]); c.moveTo(q[1][0],q[1][1]); c.lineTo(q[3][0],q[3][1]); c.stroke();});
    }
    if(s.edge!=null&&s.poly.length>=3&&s.edge<s.poly.length){
      const a=T(s.poly[s.edge]),b=T(s.poly[(s.edge+1)%s.poly.length]); c.lineWidth=5; c.strokeStyle='#f2a900'; c.beginPath(); c.moveTo(a[0],a[1]); c.lineTo(b[0],b[1]); c.stroke();
      if(lay&&!lay.err){const v=bearingVec(lay.bearing),mx=(a[0]+b[0])/2,my=(a[1]+b[1])/2; arrow(c,mx,my,mx+v[0]*30,my+v[1]*30,'#f2a900',3);}
    } else if(s.ridge&&s.dir&&s.poly.length>=3){
      const a=T(s.ridge[0]),b=T(s.ridge[1]); c.setLineDash([9,6]); c.lineWidth=3; c.strokeStyle='#f2a900'; c.beginPath(); c.moveTo(a[0],a[1]); c.lineTo(b[0],b[1]); c.stroke(); c.setLineDash([]);
      if(lay&&!lay.err){const v=bearingVec(lay.bearing),mx=(a[0]*0.6+b[0]*0.4),my=(a[1]*0.6+b[1]*0.4); arrow(c,mx+v[0]*6,my+v[1]*6,mx+v[0]*36,my+v[1]*36,'#f2a900',3);}
    }
    if(isSel)s.poly.forEach(p=>{const q=T(p);c.beginPath();c.arc(q[0],q[1],5,0,7);c.fillStyle='#fff';c.fill();c.lineWidth=2;c.strokeStyle=col;c.stroke();});
    const q=T(centroid(s.poly)); if(!o.noTags)tag(c,q[0],q[1],`${s.nombre||'Superficie'}${lay&&!lay.err?' · '+(r?r.P:lay.n)+' paneles':''}`,col,o.fs);
  });
  (S.plano.zonas||[]).forEach(z=>{if(!z.poly||z.poly.length<3)return;
    const sel=o.ui&&cv.zsel===z.id; c.save(); c.beginPath(); z.poly.forEach((p,j)=>{const q=T(p); j?c.lineTo(q[0],q[1]):c.moveTo(q[0],q[1]);}); c.closePath();
    c.fillStyle=sel?'rgba(214,60,50,.45)':'rgba(214,60,50,.28)'; c.fill(); c.clip();
    const xs=z.poly.map(p=>T(p)[0]), ys=z.poly.map(p=>T(p)[1]), x0=Math.min(...xs), x1=Math.max(...xs), y0=Math.min(...ys), y1=Math.max(...ys);
    c.strokeStyle='rgba(160,30,25,.55)'; c.lineWidth=1; for(let t=x0-(y1-y0);t<x1;t+=7){c.beginPath(); c.moveTo(t,y1); c.lineTo(t+(y1-y0),y0); c.stroke();}
    c.restore(); c.beginPath(); z.poly.forEach((p,j)=>{const q=T(p); j?c.lineTo(q[0],q[1]):c.moveTo(q[0],q[1]);}); c.closePath();
    c.setLineDash([5,3]); c.lineWidth=sel?2.5:1.5; c.strokeStyle='#a01e19'; c.stroke(); c.setLineDash([]);});
  if(o.labels){drawChains(c,T,paint,o.lfs?Math.max(1.4,o.lfs/7):1.6); drawStringLabels(c,T,paint,o.lfs||12);}
  else if(o.ui&&cv.mode==='mover'){drawChains(c,T,paint,1.5); drawStringLabels(c,T,paint,11);}
  else if(o.ui){let big=false; for(const [,p] of paint){const r=p.lay.px[p.idx[0]]; if(r){const a=T(r[0]),b=T(r[2]); big=Math.min(Math.abs(b[0]-a[0])||99,Math.abs(b[1]-a[1])||99)>22||Math.hypot(b[0]-a[0],b[1]-a[1])>40;} break;} if(big){drawChains(c,T,paint,1.5); drawStringLabels(c,T,paint,11);}}
  return st;
}
/* leyenda de colores: una entrada por MPPT con paneles dibujados */
function legendItems(st){
  const paint=panelPaint(st), seen=new Map();
  for(const [,p] of paint)p.col.forEach(k=>{if(k&&!seen.has(k.mp.idx))seen.set(k.mp.idx,k.mp);});
  const multi=st.cant>1||[...seen.values()].some(m=>m.unit>1);
  return [...seen.values()].sort((a,b)=>a.idx-b.idx).map(m=>({c:mpCol(m.idx),t:`${multi?'Equipo '+m.unit+' · ':''}MPPT ${m.inp}: ${m.strs} × ${m.n}`}));
}
function drawLegend(c,x,y,items,fs){
  if(!items.length)return;
  c.font=`600 ${fs}px Barlow,sans-serif`; const lh=fs+7, sw=fs, w=Math.max(...items.map(it=>c.measureText(it.t).width))+sw+22, h=items.length*lh+8;
  c.fillStyle='rgba(255,255,255,.9)'; c.fillRect(x,y-h,w,h);
  items.forEach((it,i)=>{const yy=y-h+4+i*lh+lh/2; c.fillStyle=it.c; c.fillRect(x+7,yy-sw/2,sw,sw); c.fillStyle='#1d2a33'; c.textAlign='left'; c.textBaseline='middle'; c.fillText(it.t,x+sw+13,yy+0.5);});
}
function cvDraw(){
  const c=cv.ctx; if(!c||!cv.W)return;
  c.clearRect(0,0,cv.W,cv.H); c.fillStyle='#d5dee5'; c.fillRect(0,0,cv.W,cv.H);
  if(!imgReady()){c.fillStyle='#55616b';c.font='500 15px Barlow,sans-serif';c.textAlign='center';c.textBaseline='middle';c.fillText('Elegí una captura de Google Earth o Google Maps, o un plano (JPG, PNG o PDF).',cv.W/2,cv.H/2);return;}
  c.imageSmoothingEnabled=true; c.imageSmoothingQuality='high'; c.drawImage(planoImg,cv.x,cv.y,S.plano.w*cv.k,S.plano.h*cv.k);
  const e=S.plano.esc;
  if(e&&e.a&&e.b&&cv.mode!=='escala'&&cv.mode!=='escala-m'){const a=toS(e.a),b=toS(e.b); c.setLineDash([7,5]); c.lineWidth=2.5; c.strokeStyle='#f2a900'; c.beginPath(); c.moveTo(a[0],a[1]); c.lineTo(b[0],b[1]); c.stroke(); c.setLineDash([]); tag(c,(a[0]+b[0])/2,(a[1]+b[1])/2-14,`${fmt(num(e.m),2)} m`,'#f2a900');}
  const st=drawOverlay(c,toS,{ui:true});
  drawLegend(c,10,cv.H-10,legendItems(st),12);
  const pts=(cv.mode==='dibujar'||cv.mode==='zona')?cv.tmp:(cv.mode==='escala'||cv.mode==='escala-m'||cv.mode==='norte'||cv.mode==='cumbrera')?cv.pts:[];
  if(pts.length){
    const col=cv.mode==='dibujar'?PAL[Math.max(0,S.sup.indexOf(selSup()))%PAL.length]:cv.mode==='zona'?'#d63c32':'#f2a900';
    c.lineWidth=2.5; c.strokeStyle=col; c.beginPath(); pts.forEach((p,j)=>{const q=toS(p); j?c.lineTo(q[0],q[1]):c.moveTo(q[0],q[1]);});
    if(cv.hover&&cv.mode!=='escala-m')c.lineTo(cv.hover[0],cv.hover[1]); c.stroke();
    pts.forEach((p,j)=>{const q=toS(p);c.beginPath();c.arc(q[0],q[1],j===0&&(cv.mode==='dibujar'||cv.mode==='zona')?7:5,0,7);c.fillStyle='#fff';c.fill();c.lineWidth=2;c.strokeStyle=col;c.stroke();});
  }
  drawNorth(c,cv.W-34,34,20);
}
/* ---- cargar imagen o PDF ---- */
function setPlano(src,w,h,nombre,tipo){
  const had=S.sup.some(s=>s.poly)||S.plano.esc;
  S.plano={src,w,h,nombre,tipo,esc:null,norte:0,zonas:[]};
  S.sup.forEach(s=>{s.poly=null;s.edge=null;s.dir=null;s.ridge=null;s.bloq=[];if(s.cad)s.cad.pins={};}); cv.zsel=null; cv.mov=null;
  cv.fitted=false; cv.mode=''; cv.tmp=[]; cv.pts=[];
  ensurePlanoImg(); bindStatic(); commit(true); cvUI();
  toast((had?'Imagen nueva: se borraron la escala y los dibujos anteriores. ':'')+'Ahora marcá la escala.');
}
function loadImageFile(f){
  const rd=new FileReader();
  rd.onload=()=>{const im=new Image(); im.onload=()=>{const mx=2400,sc=Math.min(1,mx/Math.max(im.width,im.height)); const c=document.createElement('canvas'); c.width=Math.round(im.width*sc); c.height=Math.round(im.height*sc); const x=c.getContext('2d'); x.fillStyle='#fff'; x.fillRect(0,0,c.width,c.height); x.drawImage(im,0,0,c.width,c.height); setPlano(c.toDataURL('image/jpeg',0.86),c.width,c.height,f.name,'imagen');}; im.onerror=()=>toast('No se pudo abrir esa imagen.'); im.src=rd.result;};
  rd.readAsDataURL(f);
}
async function loadPdfFile(f){
  toast('Abriendo el plano…');
  let lib;
  try{lib=await import(PDFJS+'pdf.min.mjs'); lib.GlobalWorkerOptions.workerSrc=PDFJS+'pdf.worker.min.mjs';}
  catch(_){toast('No se pudo cargar el lector de PDF: hace falta conexión a internet. También podés exportar el plano como imagen.');return;}
  try{const buf=await f.arrayBuffer(); pdfDoc=await lib.getDocument({data:new Uint8Array(buf)}).promise; pdfName=f.name; await renderPdfPage(1);}
  catch(err){toast('No se pudo leer ese PDF.');}
}
async function renderPdfPage(n){
  const pg=await pdfDoc.getPage(n), v1=pg.getViewport({scale:1}), sc=Math.min(6,2400/Math.max(v1.width,v1.height)), vp=pg.getViewport({scale:sc});
  const c=document.createElement('canvas'); c.width=Math.round(vp.width); c.height=Math.round(vp.height);
  const x=c.getContext('2d'); x.fillStyle='#fff'; x.fillRect(0,0,c.width,c.height);
  await pg.render({canvasContext:x,viewport:vp}).promise;
  setPlano(c.toDataURL('image/jpeg',0.9),c.width,c.height,pdfName+(pdfDoc.numPages>1?` · pág. ${n}`:''),'plano');
  const sel=$('#pdfPage'); if(pdfDoc.numPages>1){sel.innerHTML=Array.from({length:pdfDoc.numPages},(_,i)=>`<option value="${i+1}"${i+1===n?' selected':''}>Página ${i+1}</option>`).join(''); $('#pdfPages').style.display='flex';} else $('#pdfPages').style.display='none';
}
/* ---- imagen para el informe ---- */
const siteCache={};
function siteComposite(o){
  o=o||{}; const vk=o.labels?'L':'N';
  if(!imgReady())return null;
  const polys=S.sup.filter(s=>s.poly&&s.poly.length>=3);
  const st0=designStrings();
  const key=JSON.stringify([S.plano.src.length,S.plano.src.slice(-40),S.plano.esc,S.plano.norte,S.sup.map(s=>[s.poly,s.edge,s.dir,s.incl,s.orient,s.montaje,s.disp,s.nombre]),S.plano.zonas,S.panel.largo,S.panel.ancho,S.crit,S.proyecto.coords,st0.sups.map(r=>[r.P,r.n,r.s]),st0.mppts.map(m=>[m.idx,m.strs,m.n]),vk,o.R||0]);
  if(siteCache[vk]&&siteCache[vk].key===key)return siteCache[vk].url;
  const W=S.plano.w,H=S.plano.h, R=o.R||714/270;
  let x0=0,y0=0,x1=W,y1=H;
  if(polys.length){const pts=polys.flatMap(s=>s.poly); x0=Math.min(...pts.map(p=>p[0])); x1=Math.max(...pts.map(p=>p[0])); y0=Math.min(...pts.map(p=>p[1])); y1=Math.max(...pts.map(p=>p[1]));
    const mw=(x1-x0)*0.25+30, mh=(y1-y0)*0.25+30; x0-=mw; x1+=mw; y0-=mh; y1+=mh;
    let cw=x1-x0, ch=y1-y0; if(cw/ch<R){const nw=ch*R; x0-=(nw-cw)/2; x1+=(nw-cw)/2;} else {const nh=cw/R; y0-=(nh-ch)/2; y1+=(nh-ch)/2;}
    if(x1-x0>W){x0=0;x1=W;} else {if(x0<0){x1-=x0;x0=0;} if(x1>W){x0-=x1-W;x1=W;}}
    if(y1-y0>H){y0=0;y1=H;} else {if(y0<0){y1-=y0;y0=0;} if(y1>H){y0-=y1-H;y1=H;}}
  }
  const k=Math.min(1428/(x1-x0),540/(y1-y0),3), cw=Math.round((x1-x0)*k), ch=Math.round((y1-y0)*k);
  const c=document.createElement('canvas'); c.width=cw; c.height=ch; const x=c.getContext('2d');
  x.imageSmoothingQuality='high'; x.drawImage(planoImg,x0,y0,x1-x0,y1-y0,0,0,cw,ch);
  const T=p=>[(p[0]-x0)*k,(p[1]-y0)*k];
  const st=drawOverlay(x,T,{ui:false,pl:1,fs:Math.round(Math.max(12,ch/26)),st:st0,labels:!!o.labels,noTags:!!o.labels,lfs:Math.round(Math.max(13,ch/32))});
  const r=Math.max(16,Math.round(ch/18)); drawNorth(x,cw-r-14,r+18,r);
  const m=mpp(); if(m){const want=(cw*0.18)/k*m; const nice=[1,2,5,10,20,25,50,100,200,500].reduce((a,b)=>Math.abs(b-want)<Math.abs(a-want)?b:a); const L=nice/m*k, bx=16, by=ch-18;
    x.fillStyle='rgba(255,255,255,.88)'; x.fillRect(bx-8,by-24,L+16+60,32); x.fillStyle='#1d2a33'; x.fillRect(bx,by-6,L,6); x.fillStyle='#fff'; x.fillRect(bx+L/2,by-6,L/2,6); x.strokeStyle='#1d2a33'; x.lineWidth=1; x.strokeRect(bx,by-6,L,6);
    x.font=`600 ${Math.round(Math.max(12,ch/34))}px Barlow,sans-serif`; x.fillStyle='#1d2a33'; x.textAlign='left'; x.textBaseline='alphabetic'; x.fillText(`${nice} m`,bx+L+8,by);}
  const url=c.toDataURL('image/jpeg',0.88); siteCache[vk]={key,url}; return url;
}
