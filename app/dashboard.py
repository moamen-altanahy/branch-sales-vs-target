"""The analytics dashboard: one dark page over the same Postgres rows the app serves.

Its own route and its own file, so the review page keeps working exactly as it did.
Every figure is computed from branch_store / branch_month; nothing is typed in by hand.
The target is the same published rule (same month last year x (1 + growth)), and the
page says so: the dataset carries actual sales only, never official targets.
"""

import os

from . import aggregates

MONTHS = ["2014-%02d" % m for m in range(1, 13)] + ["2015-%02d" % m for m in range(1, 8)]


def _connect():
    import psycopg
    from psycopg.rows import dict_row
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row, connect_timeout=10)


def _branch_rows(month):
    """Every branch for one month with the same month a year earlier, straight from Postgres."""
    idx = MONTHS.index(month)
    base = MONTHS[idx - 12] if idx >= 12 else None
    with _connect() as con:
        cur = con.execute(
            """SELECT s.id, s.store_type, s.assortment,
                      coalesce(m.sales, 0) AS sales, coalesce(m.open_days, 0) AS open_days,
                      coalesce(b.sales, 0) AS base_sales
                 FROM branch_store s
                 LEFT JOIN branch_month m ON m.store_id = s.id AND m.month = %s
                 LEFT JOIN branch_month b ON b.store_id = s.id AND b.month = %s
                ORDER BY s.id""",
            (month, base or ""),
        )
        return base, [dict(r) for r in cur.fetchall()]


def _trend():
    with _connect() as con:
        cur = con.execute(
            "SELECT month, sum(sales)::bigint AS sales FROM branch_month GROUP BY month ORDER BY month")
        return [dict(r) for r in cur.fetchall()]


def _node(name, key, children, growth):
    actual = sum(c["actual"] for c in children)
    target = sum(c["target"] or 0 for c in children)
    with_target = sum(1 for c in children if c["target"])
    return {
        "name": name, "key": key,
        "actual": actual, "target": target,
        "attainment": round(actual / target, 4) if target else None,
        "branches": sum(c.get("branches", 1) for c in children),
        "hit": sum(c.get("hit", 0) for c in children),
        "children": children,
    }


def data(month, growth):
    if month not in MONTHS:
        month = "2015-06"
    growth = float(growth)
    g = growth / 100.0
    base, rows = _branch_rows(month)
    leaves = []
    for r in rows:
        actual = float(r["sales"] or 0)
        target = float(r["base_sales"]) * (1 + g) if base and r["base_sales"] else None
        att = (actual / target) if target else None
        status = "no_baseline" if not target else ("hit" if att >= 1 else ("near" if att >= 0.9 else "missed"))
        leaves.append({
            "key": str(r["id"]), "name": "Branch %d" % r["id"], "id": r["id"],
            "type": r["store_type"], "assortment": r["assortment"],
            "actual": round(actual, 2), "target": round(target, 2) if target else None,
            "attainment": round(att, 4) if att is not None else None,
            "status": status, "hit": 1 if status == "hit" else 0, "branches": 1,
        })

    types = {}
    for leaf in leaves:
        types.setdefault(leaf["type"], {}).setdefault(leaf["assortment"], []).append(leaf)
    type_nodes = []
    for t in sorted(types):
        ass_nodes = [_node("Assortment " + a, t + "|" + a, types[t][a], growth) for a in sorted(types[t])]
        type_nodes.append(_node("Type " + t, t, ass_nodes, growth))
    tree = _node("All branches", "all", type_nodes, growth)

    with_target = [l for l in leaves if l["target"]]
    actual_t = sum(l["actual"] for l in with_target)
    target_t = sum(l["target"] for l in with_target)
    kpi = {
        "month": month, "growth": growth, "n": len(leaves),
        "actual": round(actual_t, 2), "target": round(target_t, 2),
        "attainment": round(actual_t / target_t, 4) if target_t else None,
        "hit": sum(1 for l in leaves if l["status"] == "hit"),
        "near": sum(1 for l in leaves if l["status"] == "near"),
        "missed": sum(1 for l in leaves if l["status"] == "missed"),
        "closed": sum(1 for l in leaves if l["status"] == "no_baseline"),
    }

    totals = _trend()
    by_month = {row["month"]: int(row["sales"]) for row in totals}
    trend = []
    for row in totals:
        i = MONTHS.index(row["month"]) if row["month"] in MONTHS else None
        tgt = None
        if i is not None and i >= 12 and MONTHS[i - 12] in by_month:
            tgt = round(by_month[MONTHS[i - 12]] * (1 + g), 2)
        trend.append({"month": row["month"], "actual": int(row["sales"]), "target": tgt})

    ranked = sorted([l for l in leaves if l["attainment"] is not None], key=lambda l: l["attainment"])
    return {"kpi": kpi, "tree": tree, "trend": trend,
            "weakest": ranked[:8], "strongest": list(reversed(ranked[-8:]))}


_trend_cache = []


def branch_history(store_id, month):
    """Twelve months of one branch, for the detail panel."""
    if month not in MONTHS:
        month = "2015-06"
    idx = MONTHS.index(month)
    span = MONTHS[max(0, idx - 11): idx + 1]
    with _connect() as con:
        cur = con.execute(
            "SELECT month, sales, open_days FROM branch_month WHERE store_id = %s AND month = ANY(%s) ORDER BY month",
            (int(store_id), span))
        rows = [dict(r) for r in cur.fetchall()]
    return {"store_id": int(store_id), "months": rows}


def prime():
    """The trend is read once per request set; keep the last read for the target rule."""
    global _trend_cache
    _trend_cache = _trend()
    return _trend_cache


PAGE = """<!doctype html>
<html lang="en" dir="ltr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Branch sales vs target - analytics</title>
<style>
:root{--bg:#0b1220;--card:#111c2e;--line:#1e2c44;--ink:#e8eefb;--dim:#8ea3c4;--accent:#3fd0c9;--good:#3fd07a;--warn:#f0b429;--bad:#f2635c}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.5 "Segoe UI",Tahoma,Arial,sans-serif;overflow-x:hidden}
a{color:var(--accent)}
header{display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:space-between;padding:14px 18px;border-bottom:1px solid var(--line);background:linear-gradient(180deg,#101c30,#0b1220)}
h1{font-size:17px;margin:0;letter-spacing:.2px}
.sub{color:var(--dim);font-size:12px;margin-top:2px}
.controls{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
select,input,button{font:inherit;font-size:13px;padding:7px 9px;border-radius:8px;border:1px solid var(--line);background:#0f1a2b;color:var(--ink)}
button{cursor:pointer}
button.primary{background:var(--accent);color:#04211f;border-color:var(--accent);font-weight:700}
.tabs{display:flex;gap:6px;padding:10px 18px 0;flex-wrap:wrap}
.tabs button{background:transparent;border:1px solid var(--line);color:var(--dim);border-radius:999px;padding:6px 12px}
.tabs button.on{color:var(--ink);border-color:var(--accent);background:#0f2536}
main{padding:14px 18px 40px;max-width:1180px;margin:0 auto}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px;margin-bottom:14px}
.kpi{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:11px 13px}
.kpi b{display:block;font-size:19px;margin-bottom:3px}
.kpi span{color:var(--dim);font-size:12px}
.grid{display:grid;grid-template-columns:300px 1fr;gap:14px;align-items:start}
@media(max-width:820px){.grid{grid-template-columns:1fr}}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px}
.ring{display:flex;flex-direction:column;align-items:center;gap:6px}
.ring svg{width:220px;height:220px}
.ring .pct{font-size:26px;font-weight:700}
.ring .cap{color:var(--dim);font-size:12px;text-align:center}
.tree{font-size:13px;max-height:64vh;overflow:auto}
.node{display:flex;align-items:center;gap:8px;padding:6px 8px;border-radius:8px;cursor:pointer;border:1px solid transparent;opacity:0;transform:translateY(4px);animation:in .35s ease forwards}
.node:hover{border-color:var(--line);background:#0f1c2f}
.node .nm{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.node .amt{color:var(--dim);font-variant-numeric:tabular-nums;font-size:12px}
.bar{height:6px;border-radius:3px;background:#1a2a42;width:90px;overflow:hidden}
.bar i{display:block;height:100%;width:0;transition:width .6s ease}
.children{margin-left:16px;border-left:1px solid var(--line);padding-left:8px}
.tw{color:var(--dim);width:12px;display:inline-block}
@keyframes in{to{opacity:1;transform:none}}
table{width:100%;border-collapse:collapse;font-size:13px}
th,td{padding:7px 8px;border-bottom:1px solid var(--line);text-align:left}
th{color:var(--dim);font-weight:600;font-size:12px}
.panel{position:fixed;inset:auto 0 0 0;background:#0e1a2c;border-top:1px solid var(--accent);padding:14px 18px;transform:translateY(110%);transition:transform .3s ease;z-index:9}
.panel.on{transform:none}
.panel h3{margin:0 0 4px;font-size:15px}
.panel .sum{color:var(--dim);font-size:12px;margin:2px 0 8px}
.panel .close{position:absolute;right:14px;top:12px}
footer{color:var(--dim);font-size:11px;padding:10px 18px 24px;max-width:1180px;margin:0 auto}
[dir=rtl] th,[dir=rtl] td{text-align:right}
[dir=rtl] .children{margin-left:0;margin-right:16px;border-left:0;border-right:1px solid var(--line);padding-left:0;padding-right:8px}
[dir=rtl] .panel .close{right:auto;left:14px}
.hide{display:none}
.scroll{overflow-x:auto;-webkit-overflow-scrolling:touch}
.panel{visibility:hidden}
.panel.on{visibility:visible}
@media(max-width:480px){table{font-size:12px}th,td{padding:6px 6px}.ring svg{width:180px;height:180px}}
</style>
</head>
<body>
<header>
  <div>
    <h1 id="title">Branch sales vs target</h1>
    <div class="sub" id="sub">1,115 real Rossmann branches, monthly. The target is a published rule, not company data.</div>
  </div>
  <div class="controls">
    <select id="year" title="Year"></select>
    <select id="month" title="Month"></select>
    <label class="sub" for="growth" id="growthLab">Growth %</label>
    <input id="growth" type="number" step="0.5" value="5" style="width:70px">
    <input id="q" placeholder="Search a branch" style="width:130px">
    <button id="replay" class="primary">Replay</button>
    <button id="lang">العربية</button>
  </div>
</header>
<div class="tabs" id="tabs">
  <button data-tab="overview" class="on">Overview</button>
  <button data-tab="tree">Tree</button>
  <button data-tab="trend">Trend</button>
  <button data-tab="branches">Branches</button>
</div>
<main>
  <div class="kpis" id="kpis"></div>
  <div id="viewOverview" class="grid">
    <div class="card ring">
      <svg viewBox="0 0 200 200" aria-label="attainment against target">
        <circle cx="100" cy="100" r="82" fill="none" stroke="#1a2a42" stroke-width="14"></circle>
        <circle id="arc" cx="100" cy="100" r="82" fill="none" stroke="#3fd0c9" stroke-width="14"
                stroke-linecap="round" stroke-dasharray="515" stroke-dashoffset="515"
                transform="rotate(-90 100 100)"></circle>
        <text id="ringPct" x="100" y="98" text-anchor="middle" fill="#e8eefb" font-size="30" font-weight="700">0%</text>
        <text id="ringCap" x="100" y="122" text-anchor="middle" fill="#8ea3c4" font-size="11">of target</text>
      </svg>
      <div class="cap" id="ringFoot"></div>
    </div>
    <div class="card scroll">
      <table id="tbl"><thead></thead><tbody></tbody></table>
    </div>
  </div>
  <div id="viewTree" class="card hide"><div class="tree" id="tree"></div></div>
  <div id="viewTrend" class="card hide scroll"><div id="chart"></div></div>
  <div id="viewBranches" class="card hide scroll"><table id="btbl"><thead></thead><tbody></tbody></table></div>
</main>
<footer id="foot">Data: Rossmann Store Sales, 1,017,209 daily records for 1,115 stores (2013-01 to 2015-07), read from this app's PostgreSQL tables. The source has actual sales only; every target here is the rule same month last year x (1 + growth).</footer>
<div class="panel" id="panel">
  <button class="close" id="pclose">Close</button>
  <h3 id="ptitle"></h3>
  <div class="sum" id="psum"></div>
  <div id="pchart"></div>
</div>
<script>
var T = {
  en: {title:"Branch sales vs target", sub:"1,115 real Rossmann branches, monthly. The target is a published rule, not company data.",
       growth:"Growth %", search:"Search a branch", replay:"Replay", lang:"العربية",
       tabs:["Overview","Tree","Trend","Branches"], ofTarget:"of target",
       actual:"Actual", target:"Target", attainment:"Attainment", hit:"Branches at target", missed:"Below 90%", n:"Branches",
       foot:"Data: Rossmann Store Sales, 1,017,209 daily records for 1,115 stores (2013-01 to 2015-07), read from this app's PostgreSQL tables. The source has actual sales only; every target here is the rule same month last year x (1 + growth).",
       type:"Store type", assortment:"Assortment", branch:"Branch", table1:"Type", table2:"Assortment"},
  ar: {title:"مبيعات الفروع مقابل الهدف", sub:"1,115 فرعا حقيقيا من بيانات Rossmann، شهريا. الهدف قاعدة معلنة وليس بيانات الشركة.",
       growth:"نمو الهدف %", search:"ابحث عن فرع", replay:"إعادة", lang:"English",
       tabs:["نظرة عامة","الشجرة","الاتجاه","الفروع"], ofTarget:"من الهدف",
       actual:"الفعلي", target:"الهدف", attainment:"نسبة التحقيق", hit:"فروع حققت الهدف", missed:"تحت ٩٠٪", n:"عدد الفروع",
       foot:"البيانات: Rossmann Store Sales — 1,017,209 سجلا يوميا لـ 1,115 فرعا (2013-01 إلى 2015-07) مقروءة من جداول PostgreSQL في التطبيق. المصدر فيه مبيعات فعلية فقط؛ كل هدف هنا قاعدة: الشهر نفسه من السنة السابقة × (1 + النمو).",
       type:"نوع المتجر", assortment:"التشكيلة", branch:"الفرع", table1:"النوع", table2:"التشكيلة"}
};
var L = "en", D = null, SEL = null, OPEN = {all:true};

function money(n){ if(n==null) return "-"; return Number(n).toLocaleString("en-US",{maximumFractionDigits:0}); }
function pct(n){ return n==null? "-" : (Number(n)*100).toFixed(1)+"%"; }
function col(a){ if(a==null) return "#8ea3c4"; return a>=1? "#3fd07a" : (a>=0.9? "#f0b429" : "#f2635c"); }
function $(id){ return document.getElementById(id); }

function applyLang(){
  var t = T[L];
  document.documentElement.lang = L; document.documentElement.dir = L==="ar"?"rtl":"ltr";
  $("title").textContent=t.title; $("sub").textContent=t.sub; $("growthLab").textContent=t.growth;
  $("q").placeholder=t.search; $("replay").textContent=t.replay; $("lang").textContent=t.lang;
  $("foot").textContent=t.foot; $("ringCap").textContent=t.ofTarget;
  var tabs=document.querySelectorAll("#tabs button");
  tabs.forEach(function(b,i){ b.textContent=t.tabs[i]; });
}

function months(){
  var y=$("year").value, out=[];
  for(var m=1;m<=12;m++){ var mm=(m<10?"0":"")+m; out.push(y+"-"+mm); }
  return out;
}
function fillMonths(){
  var keep=$("month").value, opts=months().filter(function(m){ return D && D.kpi ? true : true; });
  $("month").innerHTML = opts.map(function(m){ return '<option value="'+m+'"'+(m===keep?' selected':'')+'>'+m+'</option>'; }).join("");
}

function load(){
  var m=$("month").value, g=$("growth").value||5;
  $("kpis").innerHTML='<div class="kpi"><b>...</b><span>loading</span></div>';
  fetch("/api/dash/data?month="+encodeURIComponent(m)+"&growth="+encodeURIComponent(g))
   .then(function(r){ if(!r.ok) throw new Error("HTTP "+r.status); return r.json(); })
   .then(function(d){ D=d; render(); })
   .catch(function(e){ $("kpis").innerHTML='<div class="kpi"><b>!</b><span>'+e.message+'</span></div>'; });
}

function render(){
  var t=T[L], k=D.kpi;
  var cards=[[money(k.actual),"€ "+t.actual],[money(k.target),"€ "+t.target],[pct(k.attainment),t.attainment],[k.hit,t.hit],[k.missed,t.missed],[k.n,t.n]];
  $("kpis").innerHTML = cards.map(function(c){ return '<div class="kpi"><b>'+c[0]+'</b><span>'+c[1]+'</span></div>'; }).join("");
  drawRing(k.attainment);
  var rows=[];
  (D.tree.children||[]).forEach(function(ty){
    (ty.children||[]).forEach(function(as){
      rows.push([t.type+" "+ty.key+" / "+t.assortment+" "+as.key.split("|")[1], money(as.actual), money(as.target), pct(as.attainment), as.branches]);
    });
  });
  $("tbl").querySelector("thead").innerHTML='<tr><th>'+t.table1+' / '+t.table2+'</th><th>€ '+t.actual+'</th><th>€ '+t.target+'</th><th>'+t.attainment+'</th><th>'+t.n+'</th></tr>';
  $("tbl").querySelector("tbody").innerHTML=rows.map(function(r){ return '<tr><td>'+r[0]+'</td><td>'+r[1]+'</td><td>'+r[2]+'</td><td>'+r[3]+'</td><td>'+r[4]+'</td></tr>'; }).join("");
  renderTree(); renderTrend(); renderBranches();
}

function drawRing(a){
  var arc=$("arc"), pctEl=$("ringPct");
  var v = a==null?0:Math.min(a,1.35)/1.35;
  arc.setAttribute("stroke-dasharray","515");
  arc.setAttribute("stroke-dashoffset","515");
  arc.style.stroke = col(a);
  setTimeout(function(){ arc.style.transition="stroke-dashoffset 900ms ease"; arc.setAttribute("stroke-dashoffset", String(515-515*v)); },30);
  pctEl.textContent = pct(a);
  $("ringFoot").textContent = D.kpi.month+" · "+D.kpi.growth+"% growth rule";
}

function nodeRow(n, depth, t){
  var kids = n.children||[];
  var open = n.key==="all" ? OPEN["all"]!==false : OPEN[n.key]===true;
  var tw = kids.length? (open? "−":"+") : "";
  var label = n.key.indexOf("|")>=0 ? (t.assortment+" "+n.key.split("|")[1]) : (n.name.indexOf("Type ")===0? t.type+" "+n.name.slice(5) : n.name);
  return '<div class="node" data-key="'+n.key+'" data-id="'+(n.id||"")+'" style="animation-delay:'+(depth*40)+'ms">'
    + '<span class="tw">'+tw+'</span><span class="nm">'+label+'</span>'
    + '<span class="amt">€ '+money(n.actual)+'</span>'
    + '<span class="bar"><i data-w="'+Math.max(0,Math.min(1,(n.attainment||0)/1.2))+'" style="background:'+col(n.attainment)+'"></i></span>'
    + '<span class="amt">'+pct(n.attainment)+'</span></div>'
    + (kids.length? '<div class="children'+(open?'':' hide')+'">'+kids.map(function(c){ return nodeRow(c, depth+1, t); }).join("")+'</div>' : '');
}

function renderTree(){
  var t=T[L];
  $("tree").innerHTML = nodeRow(D.tree, 0, t);
  setTimeout(function(){ document.querySelectorAll(".bar i").forEach(function(i){ i.style.width=(Number(i.dataset.w)*100)+"%"; }); },40);
  document.querySelectorAll("#tree .node").forEach(function(el){
    el.onclick = function(){
      var key=el.dataset.key, id=el.dataset.id;
      if(id){ openBranch(id); return; }
      OPEN[key] = !(OPEN[key]===true);
      renderTree();
    };
  });
}

function renderTrend(){
  var pts=D.trend.filter(function(x){ return x.actual>0; });
  if(!pts.length){ $("chart").innerHTML=""; return; }
  var w=900,h=260,pad=30, max=Math.max.apply(null,pts.map(function(p){ return Math.max(p.actual, p.target||0); }));
  function x(i){ return pad + i*(w-2*pad)/Math.max(1,pts.length-1); }
  function y(v){ return h-pad - (v/max)*(h-2*pad); }
  var line=pts.map(function(p,i){ return (i?"L":"M")+x(i).toFixed(1)+","+y(p.actual).toFixed(1); }).join(" ");
  var tl=pts.map(function(p,i){ return p.target==null? null : (i?"L":"M")+x(i).toFixed(1)+","+y(p.target).toFixed(1); }).filter(Boolean).join(" ");
  $("chart").innerHTML='<svg viewBox="0 0 '+w+' '+h+'" style="width:100%;height:auto">'
    +'<path d="'+line+'" fill="none" stroke="#3fd0c9" stroke-width="2.5"/>'
    +'<path d="'+tl+'" fill="none" stroke="#f0b429" stroke-width="2" stroke-dasharray="5 4"/>'
    + pts.map(function(p,i){ return '<circle cx="'+x(i)+'" cy="'+y(p.actual)+'" r="3" fill="#3fd0c9"/>'; }).join("")
    +'</svg><div class="sub" style="margin-top:6px"><span style="color:#3fd0c9">— actual</span> &nbsp; <span style="color:#f0b429">-- rule target</span></div>';
}

function renderBranches(){
  var t=T[L], q=($("q").value||"").toLowerCase();
  var all=[]; (D.tree.children||[]).forEach(function(ty){ (ty.children||[]).forEach(function(as){ (as.children||[]).forEach(function(b){ all.push(b); }); }); });
  if(q) all = all.filter(function(b){ return String(b.id).indexOf(q)>=0; });
  var weak = all.slice().sort(function(a,b){ return (a.attainment||9)-(b.attainment||9); }).slice(0,25);
  $("btbl").querySelector("thead").innerHTML='<tr><th>'+t.branch+'</th><th>'+t.type+'</th><th>€ '+t.actual+'</th><th>€ '+t.target+'</th><th>'+t.attainment+'</th></tr>';
  $("btbl").querySelector("tbody").innerHTML=weak.map(function(b){
    return '<tr data-id="'+b.id+'" style="cursor:pointer"><td>#'+b.id+'</td><td>'+b.type+' '+b.assortment+'</td><td>'+money(b.actual)+'</td><td>'+money(b.target)+'</td><td style="color:'+col(b.attainment)+'">'+pct(b.attainment)+'</td></tr>';
  }).join("");
  document.querySelectorAll("#btbl tbody tr").forEach(function(tr){ tr.onclick=function(){ openBranch(tr.dataset.id); }; });
}

function openBranch(id){
  var b=null;
  (D.tree.children||[]).forEach(function(ty){ (ty.children||[]).forEach(function(as){ (as.children||[]).forEach(function(x){ if(String(x.id)===String(id)) b=x; }); }); });
  if(!b) return;
  $("ptitle").textContent = T[L].branch+" #"+b.id+" · "+T[L].type+" "+b.type+" · "+T[L].assortment+" "+b.assortment;
  var diff = b.target? (b.actual-b.target) : null;
  var sentence = b.target
    ? "Sold €"+money(b.actual)+" against a rule target of €"+money(b.target)+", "+(diff>=0?"ahead by €":"short by €")+money(Math.abs(diff))+" ("+pct(b.attainment)+")."
    : "No sales in the same month a year earlier, so the rule gives no target for this branch.";
  if(L==="ar") sentence = b.target
    ? "باع €"+money(b.actual)+" مقابل هدف قاعدته €"+money(b.target)+"، "+(diff>=0?"زيادة €":"فرق €")+money(Math.abs(diff))+" ("+pct(b.attainment)+")."
    : "لا مبيعات في الشهر نفسه من السنة السابقة، فالقاعدة لا تعطي هدفا لهذا الفرع.";
  $("psum").textContent = sentence;
  $("pchart").innerHTML = '<div class="sub">loading twelve months...</div>';
  $("panel").classList.add("on");
  fetch("/api/dash/branch?id="+encodeURIComponent(b.id)+"&month="+encodeURIComponent(D.kpi.month))
   .then(function(r){ return r.json(); })
   .then(function(h){ spark(h.months); })
   .catch(function(){ $("pchart").innerHTML='<div class="sub">could not load the branch history</div>'; });
}

function spark(rows){
  if(!rows||!rows.length){ $("pchart").innerHTML='<div class="sub">no monthly rows for this branch</div>'; return; }
  var w=760,h=120,pad=18, max=Math.max.apply(null,rows.map(function(r){ return r.sales; }))||1;
  function x(i){ return pad+i*(w-2*pad)/Math.max(1,rows.length-1); }
  function y(v){ return h-pad-(v/max)*(h-2*pad); }
  var d=rows.map(function(r,i){ return (i?"L":"M")+x(i).toFixed(1)+","+y(r.sales).toFixed(1); }).join(" ");
  $("pchart").innerHTML='<svg viewBox="0 0 '+w+' '+h+'" style="width:100%;height:auto">'
    +'<path d="'+d+'" fill="none" stroke="#3fd0c9" stroke-width="2"/>'
    + rows.map(function(r,i){ return '<circle cx="'+x(i)+'" cy="'+y(r.sales)+'" r="2.5" fill="#3fd0c9"><title>'+r.month+': €'+money(r.sales)+'</title></circle>'; }).join("")
    +'</svg><div class="sub">'+rows[0].month+' → '+rows[rows.length-1].month+'</div>';
}

function setTab(name){
  document.querySelectorAll("#tabs button").forEach(function(b){ b.classList.toggle("on", b.dataset.tab===name); });
  ["overview","tree","trend","branches"].forEach(function(v){ $("view"+v.charAt(0).toUpperCase()+v.slice(1)).classList.toggle("hide", v!==name); });
  if(name==="tree") renderTree();
  if(name==="trend") renderTrend();
  if(name==="branches") renderBranches();
}

document.addEventListener("DOMContentLoaded", function(){
  applyLang();
  var years=["2014","2015"];
  $("year").innerHTML=years.map(function(y){ return '<option value="'+y+'">'+y+'</option>'; }).join("");
  $("year").value="2015";
  fillMonths(); $("month").value="2015-06";
  $("year").onchange=function(){ fillMonths(); $("month").value=$("year").value+"-06"; load(); };
  $("month").onchange=load; $("growth").onchange=load;
  $("q").oninput=function(){ setTab("branches"); };
  $("replay").onclick=function(){ OPEN={all:true}; render(); };
  $("lang").onclick=function(){ L = L==="en"?"ar":"en"; applyLang(); if(D) render(); };
  $("pclose").onclick=function(){ $("panel").classList.remove("on"); };
  document.querySelectorAll("#tabs button").forEach(function(b){ b.onclick=function(){ setTab(b.dataset.tab); }; });
  load();
});
</script>
</body>
</html>
"""
