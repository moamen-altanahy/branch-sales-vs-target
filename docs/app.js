fetch('data/cube.json').then(r=>r.json()).then(D=>{
const $=K.$,M=D.months,eur=v=>'€'+K.fmt(v),es=v=>'€'+K.short(v);
const first=M.indexOf('2014-01');const opts=M.slice(first);
const st={m:K.store.get('m',M[M.length-2]),g:K.store.get('g',5),type:K.store.get('type','all'),sel:null};
if(!opts.includes(st.m))st.m=M[M.length-2];
const ovKey=()=>'ov:'+st.m;const ovs=()=>K.store.get(ovKey(),{});
function calc(){
 const mi=M.indexOf(st.m),o=ovs(),rows=[];
 D.stores.forEach(s=>{if(st.type!=='all'&&s.type!==st.type)return;const prior=s.s[mi-12],a=s.s[mi];if(!prior)return;
  const rule=prior*(1+st.g/100),target=o[s.id]!=null?o[s.id]:rule;
  rows.push({id:s.id,type:s.type,assort:s.assort,actual:a,prior,target,rule,ov:o[s.id]!=null,var:a-target,pct:target?a/target:0,open:s.o[mi]})});
 return rows}
const stat=r=>r.actual===0?'closed':r.pct>=1?'hit':r.pct>=.9?'near':'miss';
const TAG={hit:['g',{ar:'حقق',en:'Hit'}],near:['y',{ar:'قريب',en:'Near'}],miss:['r',{ar:'لم يحقق',en:'Missed'}],closed:['r',{ar:'مقفول',en:'Closed'}]};
function head(){
 const f=$('#f-main');f.innerHTML='';
 f.append(K.select(opts.map(m=>[m,m]),st.m,v=>{st.m=v;K.store.set('m',v);all()}));
 f.append(K.select([['all',{ar:'كل الأنواع',en:'All types'}],['a','Type a'],['b','Type b'],['c','Type c'],['d','Type d']],st.type,v=>{st.type=v;K.store.set('type',v);all()}));
 const g=$('#f-g');g.innerHTML='';const inp=K.el('input',{type:'range',min:-10,max:25,step:1,value:st.g});const o=K.el('b',{},[st.g+'%']);
 inp.addEventListener('input',()=>{st.g=+inp.value;o.textContent=st.g+'%';K.store.set('g',st.g);body()});
 g.append(K.el('div',{class:'note'},[K.lang==='ar'?'نمو المستهدف عن نفس الشهر العام الماضي: ':'Target growth over the same month last year: ',o]),inp);
 $('#rule').innerHTML=K.lang==='ar'?'<b>ملاحظة مهمة:</b> الداتا الحقيقية فيها المبيعات الفعلية بس، <b>مفيش مستهدفات فيها</b>. المستهدف هنا قاعدة تقدر تغيرها: مبيعات نفس الشهر السنة اللي فاتت × (1 + النمو). وتقدر تعدل مستهدف أي فرع يدويا.':'<b>Read this first:</b> the real dataset holds actual sales only, <b>it has no targets</b>. The target here is a rule you can change: same month last year × (1 + growth). You can also override any branch target by hand.'}
function body(){
 const rows=calc(),tot=rows.reduce((a,r)=>a+r.actual,0),tg=rows.reduce((a,r)=>a+r.target,0),pri=rows.reduce((a,r)=>a+r.prior,0);
 const cnt={hit:0,near:0,miss:0,closed:0};rows.forEach(r=>cnt[stat(r)]++);
 const k=$('#k-rv');k.innerHTML='';
 [[{ar:'مبيعات فعلية',en:'Actual sales'},es(tot),st.m],[{ar:'المستهدف',en:'Target'},es(tg),(K.lang==='ar'?'نفس الشهر السابق ':'last year ')+es(pri)],[{ar:'نسبة التحقيق',en:'Attainment'},K.pct(tot/tg),(tot>=tg?'+':'')+es(tot-tg)],[{ar:'فروع حققت',en:'Branches hit'},K.fmt(cnt.hit)+' / '+K.fmt(rows.length),K.pct(cnt.hit/rows.length,0)]].forEach(a=>k.append(K.kpi(a[0],a[1],a[2])));
 const bins=[['<70%',0,.7],['70-80',.7,.8],['80-90',.8,.9],['90-100',.9,1],['100-110',1,1.1],['110-120',1.1,1.2],['120%+',1.2,99]];
 K.bars($('#c-dist'),bins.map(([l,a,b])=>({label:l,value:rows.filter(r=>r.pct>=a&&r.pct<b).length,color:a>=1?'#16a34a':a>=.9?'#d97706':'#dc2626'})),{fmt:v=>K.fmt(v)});
 const types=['a','b','c','d'].map(t=>{const rr=rows.filter(r=>r.type===t),a=rr.reduce((x,r)=>x+r.actual,0),b=rr.reduce((x,r)=>x+r.target,0);return{label:'Type '+t+' ('+rr.length+')',value:b?a/b:0,color:b&&a>=b?'#16a34a':'#d97706'}}).filter(x=>x.value);
 K.bars($('#c-type'),types,{fmt:v=>K.pct(v)});
 const sorted=[...rows].filter(r=>r.actual>0).sort((a,b)=>a.pct-b.pct);
 const mk=r=>({label:'#'+r.id+' (type '+r.type+')',value:r.pct,color:r.pct>=1?'#16a34a':r.pct>=.9?'#d97706':'#dc2626',onclick:()=>{st.sel=r.id;K.$$('nav.tabs button')[1].click();edit()}});
 K.bars($('#c-bot'),sorted.slice(0,10).map(mk),{fmt:v=>K.pct(v,0)});K.bars($('#c-top'),sorted.slice(-10).reverse().map(mk),{fmt:v=>K.pct(v,0)});
 tbl(rows);trend();
}
let T;
function tbl(rows){
 const f=$('#f-st');f.innerHTML='';
 T=K.table($('#t-st'),[{h:{ar:'الفرع',en:'Branch'},k:'id',n:1,f:v=>'#'+v},{h:{ar:'نوع',en:'Type'},k:'type'},{h:{ar:'فعلي €',en:'Actual €'},k:'actual',n:1,f:v=>K.fmt(v)},{h:{ar:'مستهدف €',en:'Target €'},k:'target',n:1,f:(v,r)=>K.fmt(v)+(r.ov?' *':'')},{h:{ar:'فرق €',en:'Variance €'},k:'var',n:1,f:v=>(v>0?'+':'')+K.fmt(v)},{h:{ar:'تحقيق',en:'Attain.'},k:'pct',n:1,f:v=>K.pct(v,1)},{h:{ar:'الحالة',en:'Status'},v:r=>stat(r),html:r=>`<span class="tag ${TAG[stat(r)][0]}">${K.t(TAG[stat(r)][1])}</span>`}],rows,{sort:5,dir:1,file:'branch-vs-target-'+st.m+'.csv',pageSize:12,onrow:r=>{st.sel=r.id;edit()}});
 edit();
}
function edit(){
 const b=$('#ed');b.innerHTML='';if(st.sel==null)return;const r=calc().find(x=>x.id===st.sel);if(!r)return;
 const inp=K.el('input',{type:'number',value:Math.round(r.target),style:'width:150px'});
 b.append(K.el('div',{class:'card',style:'background:#f8fafc'},[K.el('b',{},['#'+r.id+' | '+st.m]),K.el('div',{class:'note'},[(K.lang==='ar'?'فعلي ':'Actual ')+eur(r.actual)+' | '+(K.lang==='ar'?'قاعدة ':'rule ')+eur(r.rule)]),K.el('div',{class:'filters',style:'margin-top:8px'},[inp,K.el('button',{class:'btn',onclick:()=>{const o=ovs();o[r.id]=+inp.value;K.store.set(ovKey(),o);body()}},[K.lang==='ar'?'حفظ المستهدف':'Save target']),K.el('button',{class:'btn alt',onclick:()=>{const o=ovs();delete o[r.id];K.store.set(ovKey(),o);body()}},[K.lang==='ar'?'رجوع للقاعدة':'Reset to rule'])])]));
}
function trend(){
 const idx=M.map((_,i)=>i).filter(i=>i>=12);const act=[],tgt=[],pc=[];
 idx.forEach(i=>{let a=0,t=0;D.stores.forEach(s=>{if(st.type!=='all'&&s.type!==st.type)return;if(!s.s[i-12])return;a+=s.s[i];t+=s.s[i-12]*(1+st.g/100)});act.push(a);tgt.push(t);pc.push(t?a/t:0)});
 const lab=idx.map(i=>M[i]);
 K.line($('#c-tr'),lab,[{name:{ar:'فعلي',en:'Actual'},data:act,color:'#1e40af'},{name:{ar:'مستهدف',en:'Target'},data:tgt,color:'#d97706'}],{fmt:es,full:eur});
 K.cols($('#c-tr2'),lab,[{name:{ar:'تحقيق',en:'Attainment'},data:pc}],{fmt:v=>K.pct(v,0),full:v=>K.pct(v,1),colorFn:v=>v>=1?'#16a34a':v>=.9?'#d97706':'#dc2626'});
}
function pm(){
 const rows=Object.entries(D.promo_effect);
 K.cols($('#c-pm'),rows.map(r=>'Type '+r[0]),[{name:{ar:'بدون عرض',en:'No promo'},data:rows.map(r=>r[1].no_promo),color:'#94a3b8'},{name:{ar:'بعرض',en:'Promo'},data:rows.map(r=>r[1].promo),color:'#1e40af'}],{fmt:es,full:eur});
 const up=rows.map(r=>r[1].promo/r[1].no_promo-1);
 $('#n-pm').className='card note';$('#n-pm').textContent=K.lang==='ar'?`يوم العرض بيبيع أكتر بحوالي ${K.pct(Math.min(...up),0)} إلى ${K.pct(Math.max(...up),0)} حسب نوع الفرع (متوسط الأيام المفتوحة فقط). ده ارتباط مش سببية: العروض بتتحط في الأيام اللي أصلا فيها زحمة.`:`A promo day sells about ${K.pct(Math.min(...up),0)} to ${K.pct(Math.max(...up),0)} more depending on store type (open days only). This is correlation, not proof of cause: promos are scheduled on days that are already busy.`;
}
const sub=()=>$('#sub').textContent=K.lang==='ar'?`${K.fmt(D.raw.rows)} سجل مبيعات يومية حقيقية لـ ${K.fmt(D.raw.stores)} فرع Rossmann، من ${D.raw.date_from} إلى ${D.raw.date_to}.`:`${K.fmt(D.raw.rows)} real daily sales records for ${K.fmt(D.raw.stores)} Rossmann stores, ${D.raw.date_from} to ${D.raw.date_to}.`;
$('#foot').innerHTML=`<span data-ar="البيانات: Rossmann Store Sales (بيانات مسابقة Kaggle، 1,115 صيدلية في ألمانيا). الداتا مفيهاش مستهدفات، المستهدف قاعدة قابلة للتعديل. الكود مفتوح." data-en="Data: Rossmann Store Sales (Kaggle competition data, 1,115 drugstores in Germany). The data has no targets; the target is an editable rule. Open code."></span> <a href="https://www.kaggle.com/c/rossmann-store-sales">kaggle.com/c/rossmann-store-sales</a>`;
$('#lang').onclick=()=>K.setLang(K.lang==='ar'?'en':'ar');
function all(){K.i18n();$('#lang').textContent=K.lang==='ar'?'English':'العربية';sub();head();body();pm()}
K.onLang(all);all();K.tabs();
});
