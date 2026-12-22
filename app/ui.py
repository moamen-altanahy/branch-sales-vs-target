PAGE = "<!doctype html>\n<html lang=\"ar\" dir=\"rtl\">\n<head>\n<meta charset=\"utf-8\">\n<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">\n<title>مبيعات الفروع مقابل الهدف</title>\n<style>\n*{box-sizing:border-box}\nbody{font-family:Tahoma,'Segoe UI',Arial,sans-serif;direction:rtl;margin:0;background:#f4f6f8;color:#1c2733}\nheader{background:#1d4f91;color:#fff;padding:18px 16px}\nheader h1{margin:0 0 6px;font-size:20px}\nheader p{margin:0;font-size:13px;opacity:.92}\nmain{max-width:960px;margin:0 auto;padding:14px}\n#tables{overflow-x:auto}\n.row{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:12px;align-items:center}\nselect,input,button,a.dl{font-family:inherit;font-size:13px;padding:8px 10px;border:1px solid #ccd5dd;border-radius:8px;background:#fff;color:#1c2733}\na.dl{display:inline-block;text-decoration:none;border-color:#1d4f91;color:#1d4f91;font-weight:700}\na.dl:hover{background:#1d4f91;color:#fff}\n.kpis{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px;margin-bottom:14px}\n.kpi{background:#fff;border:1px solid #e2e8ee;border-radius:10px;padding:12px}\n.kpi b{display:block;font-size:19px;margin-bottom:4px}\n.kpi span{font-size:12px;color:#5b6b7b}\ntable{display:table;width:100%;border-collapse:collapse;background:#fff;border-radius:10px;overflow:hidden;margin-bottom:14px;font-size:13px}\nth,td{padding:8px 10px;border-bottom:1px solid #eef1f4;text-align:right}\nth{background:#eef3f6;font-size:12px;color:#41505f}\nh2{font-size:16px;margin:18px 0 8px}\n@media(max-width:480px){th,td{padding:6px 6px;font-size:12px}th.c-type,td.c-type{display:none}.kpi b{font-size:17px}}\nfooter{max-width:960px;margin:0 auto;padding:14px;font-size:12px;color:#5b6b7b}\n</style>\n</head>\n<body>\n<header><h1>مبيعات الفروع مقابل الهدف</h1><p>مراجعة شهرية لـ 1,115 فرعا: الفعلي مقابل هدف محسوب بقاعدة واضحة، مع ترتيب الفروع حسب التحقيق.</p></header>\n<main>\n<div class=\"row\" id=\"controls\"><label>الشهر</label><select id=\"month\"><option value=\"2014-01\">2014-01</option><option value=\"2014-02\">2014-02</option><option value=\"2014-03\">2014-03</option><option value=\"2014-04\">2014-04</option><option value=\"2014-05\">2014-05</option><option value=\"2014-06\">2014-06</option><option value=\"2014-07\">2014-07</option><option value=\"2014-08\">2014-08</option><option value=\"2014-09\">2014-09</option><option value=\"2014-10\">2014-10</option><option value=\"2014-11\">2014-11</option><option value=\"2014-12\">2014-12</option><option value=\"2015-01\">2015-01</option><option value=\"2015-02\">2015-02</option><option value=\"2015-03\">2015-03</option><option value=\"2015-04\">2015-04</option><option value=\"2015-05\">2015-05</option><option value=\"2015-06\" selected>2015-06</option><option value=\"2015-07\">2015-07</option></select><label>نمو الهدف %</label><input id=\"growth\" type=\"number\" value=\"5\" step=\"0.5\" style=\"width:80px\"></div>\n<div class=\"kpis\" id=\"kpis\"><div class=\"kpi\"><b>…</b><span>جارٍ التحميل</span></div></div>\n<div id=\"tables\"><p style=\"padding:12px;opacity:.75\">جارٍ تحميل الجداول…</p></div>\n<div class=\"row\" id=\"dls\"></div>\n</main>\n<footer>البيانات: Rossmann Store Sales — 1,017,209 سجلا يوميا لـ 1,115 فرعا (2013-01 إلى 2015-07). الهدف قاعدة قابلة للتعديل: مبيعات الشهر نفسه من السنة السابقة × (1 + النمو). لا توجد أهداف رسمية في المصدر.</footer>\n<script>\nconst CFG = {\"url\": function(){var m=document.getElementById('month').value,g=document.getElementById('growth').value||5;return '/api/review?month='+m+'&growth='+g;}, \"kpis\": [{\"key\": \"a\", \"label\": \"المبيعات الفعلية €\", \"fmt\": \"money\", \"value\": function(d){return d.kpi.actual;}}, {\"key\": \"t\", \"label\": \"الهدف €\", \"fmt\": \"money\", \"value\": function(d){return d.kpi.target;}}, {\"key\": \"at\", \"label\": \"نسبة التحقيق\", \"fmt\": \"pct\", \"value\": function(d){return d.kpi.attainment;}}, {\"key\": \"h\", \"label\": \"فروع حققت الهدف\", \"fmt\": \"num\", \"value\": function(d){return d.kpi.hit;}}, {\"key\": \"mi\", \"label\": \"فروع دون 90%\", \"fmt\": \"num\", \"value\": function(d){return d.kpi.missed;}}, {\"key\": \"n\", \"label\": \"عدد الفروع\", \"fmt\": \"num\", \"value\": function(d){return d.kpi.n;}}], \"tables\": [{\"title\": \"أضعف 10 فروع تحقيقا\", \"rows\": function(d){return d.branches;}, \"limit\": 10, \"cols\": [{\"k\": \"id\", \"label\": \"الفرع\", \"map\": {\"prefix\": \"فرع \"}}, {\"k\": \"type\", \"label\": \"النوع\", \"cls\": \"c-type\", \"map\": {\"a\": \"أ\", \"b\": \"ب\", \"c\": \"ج\", \"d\": \"د\"}}, {\"k\": \"actual\", \"label\": \"الفعلي €\", \"fmt\": \"money\"}, {\"k\": \"target\", \"label\": \"الهدف €\", \"fmt\": \"money\"}, {\"k\": \"attainment\", \"label\": \"التحقيق\", \"fmt\": \"pct\"}, {\"k\": \"status\", \"label\": \"الحالة\", \"map\": {\"hit\": \"حقّق الهدف\", \"near\": \"قريب ٩٠٪+\", \"missed\": \"دون الهدف\", \"no_baseline\": \"لا سنة سابقة\", \"closed\": \"مغلق\"}}]}], \"downloads\": [{\"label\": \"تنزيل الفروع (CSV)\", \"href\": function(){var m=document.getElementById('month').value,g=document.getElementById('growth').value||5;return '/api/branches.csv?month='+m+'&growth='+g;}}, {\"label\": \"تنزيل الاتجاه الشهري (CSV)\", \"href\": function(){var g=document.getElementById('growth').value||5;return '/api/trend.csv?growth='+g;}}], \"bind\": function(load){load();document.getElementById('month').addEventListener('change',load);document.getElementById('growth').addEventListener('change',load);}};\n\nfunction fmt(v, f){\n  if(v==null) return \"-\";\n  if(f===\"money\") return Number(v).toLocaleString(\"en-US\",{minimumFractionDigits:2,maximumFractionDigits:2});\n  if(f===\"pct\") return (Number(v)*100).toFixed(1)+\"%\";\n  if(f===\"num\") return Number(v).toLocaleString(\"en-US\");\n  return v;\n}\nasync function load(){\n  let d;\n  try { d = await (await fetch(CFG.url())).json(); }\n  catch (e) {\n    document.getElementById(\"kpis\").innerHTML = '<div class=\"kpi\"><b>!</b><span>تعذر تحميل البيانات</span></div>';\n    document.getElementById(\"tables\").innerHTML = '<p style=\"padding:12px\">تعذر تحميل الجداول، جرّب تحديث الصفحة.</p>';\n    return;\n  }\n  const k = document.getElementById(\"kpis\"); k.innerHTML=\"\";\n  CFG.kpis.forEach(function(def){\n    const el=document.createElement(\"div\"); el.className=\"kpi\";\n    el.innerHTML=\"<b>\"+fmt(def.value?def.value(d):d[def.key],def.fmt)+\"</b><span>\"+def.label+\"</span>\";\n    k.appendChild(el);\n  });\n  const t = document.getElementById(\"tables\"); t.innerHTML=\"\";\n  CFG.tables.forEach(function(def){\n    const h=document.createElement(\"h2\"); h.textContent=def.title; t.appendChild(h);\n    const rows=(def.rows(d)||[]).slice(0,def.limit||10);\n    const tb=document.createElement(\"table\");\n    let html=\"<tr>\"+def.cols.map(function(c){return '<th class=\"'+(c.cls||'')+'\">'+c.label+'</th>';}).join(\"\")+\"</tr>\";\n    rows.forEach(function(r){\n      html+=\"<tr>\"+def.cols.map(function(c){var v=def.val?def.val(r,c.k):r[c.k];var cls=c.cls||'';var cell;if(c.map){var t=c.map[v];if(t===undefined)t=(v==null?'-':v);cell=(c.map.prefix||'')+t;}else{cell=fmt(v,c.fmt);}return '<td class=\"'+cls+'\">'+cell+'</td>';}).join(\"\")+\"</tr>\";\n    });\n    tb.innerHTML=html; t.appendChild(tb);\n  });\n  const dl=document.getElementById(\"dls\"); dl.innerHTML=\"\";\n  CFG.downloads.forEach(function(def){\n    const a=document.createElement(\"a\"); a.className=\"dl\"; a.textContent=def.label; a.href=def.href(); dl.appendChild(a);\n  });\n}\ndocument.addEventListener(\"DOMContentLoaded\", function(){\n  (CFG.bind||function(){})(load);\n  if(!(CFG.bind)) load();\n});\n\n</script>\n</body>\n</html>"

_NCSS = """<style>
.nlist{display:flex;flex-direction:column;gap:8px;margin-top:10px}
.nitem{background:#fff;border:1px solid #e3e8ee;border-radius:8px;padding:8px 10px}
.nmeta{display:flex;justify-content:space-between;gap:8px;font-size:12px;color:#5b6b7b;margin-bottom:4px}
.nbody{font-size:13px;line-height:1.5;overflow-wrap:anywhere}
.nempty{font-size:12px;color:#5b6b7b;margin:8px 0 0}
</style>"""

_NHTML = """<section id="targets"><h2>\u0623\u0647\u062f\u0627\u0641 \u0627\u0644\u0641\u0631\u0648\u0639 \u0627\u0644\u0645\u0639\u062a\u0645\u062f\u0629</h2>
<p style="font-size:12px;color:#5b6b7b;margin:0 0 8px">\u0627\u062e\u062a\u0631 \u0641\u0631\u0639\u0627 \u0648\u0634\u0647\u0631\u0627 \u0648\u0627\u0643\u062a\u0628 \u0627\u0644\u0647\u062f\u0641 \u0628\u0627\u0644\u0645\u0628\u0644\u063a. \u0627\u0644\u0647\u062f\u0641 \u064a\u064f\u062d\u0641\u0638 \u0641\u064a \u0642\u0627\u0639\u062f\u0629 \u0628\u064a\u0627\u0646\u0627\u062a Postgres \u0648\u064a\u064f\u0637\u0628\u064e\u0651\u0642 \u0639\u0644\u0649 \u062c\u062f\u0648\u0644 \u0627\u0644\u0641\u0631\u0648\u0639 \u0644\u0643\u0644 \u0632\u0627\u0626\u0631.</p>
<div class="row"><input id="tstore" type="number" min="1" placeholder="\u0631\u0642\u0645 \u0627\u0644\u0641\u0631\u0639" style="width:110px"><select id="tmonth">{months}</select><input id="tval" type="number" min="1" step="100" placeholder="\u0627\u0644\u0647\u062f\u0641 \u20ac" style="width:120px"><button id="tsave">\u0627\u0639\u062a\u0645\u0627\u062f \u0627\u0644\u0647\u062f\u0641</button></div>
<div id="tmsg" style="font-size:12px;color:#b3352b"></div>
<div id="tlist" class="nlist"></div></section>"""

_NJS = """(function(){
function esc(s){return String(s).replace(/[&<>]/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;"}[c];});}
function money(n){return Number(n).toLocaleString("en-US",{maximumFractionDigits:0});}
function pct(n){return (n*100).toFixed(1)+"%";}
function growth(){var g=document.getElementById("growth");return (g&&g.value)||5;}
function show(){
  fetch("/api/targets").then(function(r){return r.json();}).then(function(d){
    var ns=d.targets||[];var t=document.getElementById("tlist");
    if(!ns.length){t.innerHTML='<p class="nempty">\u0644\u0627 \u0623\u0647\u062f\u0627\u0641 \u0645\u0639\u062a\u0645\u062f\u0629 \u0628\u0639\u062f.</p>';return;}
    var months={};ns.forEach(function(x){months[x.month]=1;});
    var keys=Object.keys(months).slice(0,3);
    Promise.all(keys.map(function(m){return fetch("/api/review?month="+m+"&growth="+growth()).then(function(r){return r.json();});})).then(function(res){
      var idx={};
      res.forEach(function(dd){(dd.branches||[]).forEach(function(b){idx[dd.kpi.month+"#"+b.id]=b;});});
      var h="";
      ns.forEach(function(x){
        var b=idx[x.month+"#"+x.store_id]||{};
        h+='<div class="nitem"><div class="nmeta"><span>\u0627\u0644\u0641\u0631\u0639 '+esc(x.store_id)+' \u00b7 '+esc(x.month)+'</span><span>'+esc((x.updated_at||"").slice(0,10))+'</span></div><div class="nbody">\u0627\u0644\u0647\u062f\u0641 '+money(x.target)+' \u20ac';
        if(b.actual!==undefined&&b.actual!==null){h+=' \u00b7 \u0627\u0644\u0641\u0639\u0644\u064a '+money(b.actual)+' \u20ac';}
        if(b.attainment!==undefined&&b.attainment!==null){h+=' \u00b7 \u0627\u0644\u062a\u062d\u0642\u064a\u0642 '+pct(b.attainment);}
        h+='</div></div>';
      });
      t.innerHTML=h;
    });
  }).catch(function(){});
}
document.addEventListener("DOMContentLoaded",function(){
  show();
  document.getElementById("tsave").addEventListener("click",function(){
    var msg=document.getElementById("tmsg");msg.textContent="";
    var body={store_id:Number(document.getElementById("tstore").value),month:document.getElementById("tmonth").value,target:Number(document.getElementById("tval").value)};
    fetch("/api/targets",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)}).then(function(r){
      if(!r.ok){return r.json().then(function(e){throw new Error(e.detail||"error");});}
      document.getElementById("tval").value="";
      show();
      if(typeof load==="function"){load();}
    }).catch(function(e){msg.textContent="\u062a\u0639\u0630\u0631 \u0627\u0644\u062d\u0641\u0638: "+e.message;});
  });
});
})();"""

PAGE = PAGE.replace('<div class="row" id="dls"></div>',
                    '<div class="row" id="dls"></div>' + _NHTML + _NCSS, 1)
PAGE = PAGE.replace('</script>', _NJS + '</script>', 1)


# In-app changelog badge shown in the running product.
UPGRADE_BADGE = r'''<style id="upgrade-badge-pad">body{padding-bottom:56px}</style><script id="upgrade-badge">(function(){
if (window.__upgradeBadgeLoaded) return; window.__upgradeBadgeLoaded = true;
var CFG = {"title": "What changed in this app", "sub": "Upgraded on four axes. Everything below is running in the app you are looking at.", "tests": "9 → 15", "axes": [{"title": "Error handling", "points": ["Every API response carries X-Request-ID and X-Response-Time-ms.", "An unknown ?section= is a 400 with a JSON message, not an empty panel."]}, {"title": "Permissions and security", "points": ["Security headers on every response: nosniff, frame-deny, referrer-policy, HSTS.", "Saving a target is limited to 20 per hour per client and answers 429 after that."]}, {"title": "Performance with larger data", "points": ["Responses are gzipped.", "?section= returns one block of the summary instead of recomputing all of them."]}, {"title": "Reliable tests", "points": ["The suite grew from 9 to 15: the API contract, the 400 on a bad section, the 429 on the write limit, and the headers."]}], "meta": "Checked on the live URL after the deploy."};
var host = document.createElement('div');
host.setAttribute('data-upgrade-badge','1');
host.style.cssText = 'position:fixed;z-index:2147483000;inset-inline-start:12px;bottom:12px;';
var root = host.attachShadow({mode:'open'});
var css = ''
+'*{box-sizing:border-box;font-family:inherit}'
+'.pill{display:inline-flex;align-items:center;gap:6px;background:#0f766e;color:#fff;border:0;border-radius:999px;padding:7px 12px;font:600 12px/1 "Segoe UI",Tahoma,Arial,sans-serif;cursor:pointer;box-shadow:0 2px 10px rgba(0,0,0,.18);opacity:.92}'
+'.pill:hover,.pill:focus-visible{opacity:1;outline:2px solid #fff;outline-offset:2px}'
+'.pill .dot{width:6px;height:6px;border-radius:50%;background:#5eead4}'
+'.wrap{position:fixed;inset:0;background:rgba(10,20,25,.45);display:none}'
+'.wrap[data-open="1"]{display:block}'
+'.panel{position:fixed;inset-inline:0;bottom:0;max-height:78vh;overflow:auto;background:#fff;color:#14232b;border-radius:14px 14px 0 0;padding:16px 16px calc(16px + env(safe-area-inset-bottom));box-shadow:0 -6px 30px rgba(0,0,0,.25);font:14px/1.6 "Segoe UI",Tahoma,Arial,sans-serif;direction:ltr;text-align:left}'
+'.panel h4{margin:0 0 2px;font-size:15px}'
+'.panel .sub{color:#52636d;font-size:12px;margin:0 0 10px}'
+'.panel .axis{border-top:1px solid #e6edf1;padding:9px 0 4px}'
+'.panel .axis b{display:block;font-size:13px;color:#0f766e;margin-bottom:2px}'
+'.panel ul{margin:2px 0 0;padding-inline-start:18px;font-size:12.5px;color:#243642}'
+'.panel li{margin:2px 0}'
+'.panel .close{position:absolute;inset-inline-end:12px;top:12px;background:#eef3f6;border:0;border-radius:8px;width:30px;height:30px;font-size:16px;line-height:1;cursor:pointer;color:#14232b}'
+'.panel .meta{margin-top:10px;font-size:11.5px;color:#52636d}'
+'@media(min-width:640px){.panel{inset-inline:auto;inset-inline-start:50%;transform:translateX(-50%);width:min(560px,92vw);border-radius:14px;bottom:16px}}';
var style = document.createElement('style'); style.textContent = css;
var btn = document.createElement('button');
btn.className='pill'; btn.type='button';
btn.setAttribute('aria-haspopup','dialog');
btn.innerHTML = '<span class="dot"></span>v2 &middot; <span data-tests>'+CFG.tests+' tests</span> &middot; what changed';
// The count in this badge is a claim like any other: replace it with the number CI measured for
// this deployment instead of leaving it frozen at the day it was written.
fetch('/status.json', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (d) {
  var t = (d.tests && d.tests.total) || (d.ci && d.ci.tests && d.ci.tests.total);
  if (!t) return;
  var el = root.querySelector('[data-tests]');
  if (el) el.textContent = t + ' tests';
}).catch(function () {});
var wrap = document.createElement('div'); wrap.className='wrap';
var panel = document.createElement('div'); panel.className='panel'; panel.setAttribute('role','dialog'); panel.setAttribute('aria-modal','true');
var axes = CFG.axes.map(function(a){ return '<div class="axis"><b>'+a.title+'</b><ul>'+a.points.map(function(p){return '<li>'+p+'</li>';}).join('')+'</ul></div>'; }).join('');
panel.innerHTML = '<button class="close" aria-label="Close">&times;</button><h4>'+CFG.title+'</h4><p class="sub">'+CFG.sub+'</p>'+axes+'<p class="meta">'+CFG.meta+'</p>';
wrap.appendChild(panel); root.appendChild(style); root.appendChild(btn); root.appendChild(wrap);
function open(){ wrap.setAttribute('data-open','1'); panel.querySelector('.close').focus(); }
function close(){ wrap.removeAttribute('data-open'); btn.focus(); }
btn.addEventListener('click', open);
panel.querySelector('.close').addEventListener('click', close);
wrap.addEventListener('click', function(e){ if (e.target === wrap) close(); });
document.addEventListener('keydown', function(e){ if (e.key === 'Escape' && wrap.getAttribute('data-open') === '1') close(); });
(document.body || document.documentElement).appendChild(host);
})();</script>'''
PAGE = PAGE.replace('</body>', UPGRADE_BADGE + '</body>')
