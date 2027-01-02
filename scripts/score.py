import json
clamp=lambda x:max(0,min(1,x))
S=[
# ticker,name,price,asof,target,pe,pe_note,growth,growth_note
('NVDA', 'Nvidia', 134.85, 'Dec 31', 231.9, 9.34, 'forward P/E (StockAnalysis)', 69, 'FY28 revenue consensus'),
('MSFT', 'Microsoft', 457.31, 'Dec 31', 635.32, 19.01, 'price / FY27 EPS est.', 19, 'FY27 revenue est.'),
('AAPL', 'Apple', 337.33, 'Dec 31', 350.33, 35.82, 'price / FY27 EPS est.', 8.5, 'Dec-qtr revenue guide midpoint'),
('GOOGL', 'Alphabet', 281.25, 'Dec 31', 393.44, 18.24, 'price / 2027 EPS est.', 27, '2027 revenue est.'),
('AMZN', 'Amazon', 270.02, 'Dec 31', 327.2, 25.21, 'price / 2027 EPS est.', 16, '2027 revenue est.'),
('META', 'Meta', 703.13, 'Dec 31', 840.88, 19.75, 'price / 2027 EPS est.', 23, '2027 revenue (JPMorgan)'),
('AVGO', 'Broadcom', 386.85, 'Dec 31', 502.07, 19.58, 'forward P/E', 100, 'next-qtr revenue guide'),
('TSM', 'TSMC', 339.09, 'Dec 31', 592.09, 14.22, 'price / 2027 EPS est.', 51, 'recent revenue growth'),
('ORCL', 'Oracle', 111.04, 'Dec 31', 204.25, 13.69, 'price / (latest-qtr EPS x4)', 38, 'next-qtr revenue guide'),
('ANT', 'Anthropic', 144.7, 'Dec 31', 149.08, None, 'loss-making: no P/E', 149, '2027 revenue est.'),
('AMD', 'AMD', 466.37, 'Dec 31', 643.33, 26.36, 'price / 2027 EPS est.', 84, '2027 revenue consensus'),
('MU', 'Micron', 680.03, 'Dec 31', 1287.37, 3.94, 'price / FY27 EPS est.', 107, 'FY27 revenue consensus'),
('ASML', 'ASML', 1354.29, 'Dec 31', 1965.14, 24.17, 'est. from 2027 profit forecast', 29.7, '2027 sales est.'),
('ARM', 'Arm', 171.56, 'Dec 31', 264.9, 57.1, 'price / FY28 EPS est.', 37, 'FY28 revenue est.'),
('MRVL', 'Marvell', 155.54, 'Dec 31', 254.86, 20.68, 'forward P/E', 80, 'FY28 company guide'),
('PLTR', 'Palantir', 210.54, 'Dec 31', 224.84, 76.06, 'forward P/E', 96, 'latest-quarter growth'),
('CRWV', 'CoreWeave', 51.57, 'Dec 31', 105.68, None, 'loss-making: no P/E', 86, 'avg/yr 2026-28 est.'),
('VRT', 'Vertiv', 176.13, 'Dec 31', 306.89, 24.58, 'price / 2026 EPS guide', 61, 'latest-quarter growth'),
('CRM', 'Salesforce', 152.53, 'Dec 31', 244.93, 10.13, 'forward P/E', 8, 'guided floor ~8%'),
('ANET', 'Arista', 228.02, 'Dec 31', 249.65, 37.72, 'price / 2027 EPS est.', 39, '2027 company guide'),
]
# Safety score 0-100 (higher = fewer known risks). Judgment from news, reason shown.
RISK={"NVDA":(35,"SEC probe, CEO change; chip-export bill becoming law (Trump won't veto); S&P cut credit rating"),
"MSFT":(80,"Strong cash; OpenAI exposure and heavy capex"),
"AAPL":(85,"$136B free cash flow; slow growth"),
"GOOGL":(75,"$561B backlog; Q3 EPS miss, heavy capex"),
"AMZN":(75,"AWS speeding up; ~$220B capex"),
"META":(60,"$16.8B teen-safety settlement, negative Q3 free cash flow, capex"),
"AVGO":(60,"Depends on a few AI-lab customers"),
"TSM":(60,"Taiwan geopolitical risk; margin dilution"),
"ORCL":(30,"Negative free cash flow, debt; FT: ~$13B customer refunds on chip export rules"),
"ANT":(30,"New listing; state AG lawsuit; losses expected 2027; share unlocks Jan 5 & 19"),
"AMD":(65,"Rack deliveries must land on time; PC market slump"),
"MU":(45,"Memory prices may peak in 2027; boom-bust industry"),
"ASML":(65,"Congress passed MATCH Act curbing China sales; possible order pause"),
"ARM":(60,"Phone royalties stalling; very high valuation"),
"MRVL":(45,"All-stock Lumentum deal: dilution and integration risk"),
"PLTR":(55,"Very expensive (~65x earnings); stock-based pay"),
"CRWV":(15,"Losing money, heavy debt; analyst bankruptcy warning; dropped from Nasdaq 100"),
"VRT":(55,"Down 54% from May high; analyst downgrades"),
"CRM":(65,"Guidance cut; AI could disrupt software seats"),
"ANET":(75,"Few big customers; margin pressure")}
# WATCH: stocks outside the 20 that the user follows (CoreWeave is already in the 20). Scored with the same formulas but NOT part of the 20-stock lists or
# history; watch.json shows each one's scores and the rank it would have if added to each list (out of 21).
W=[
('IREN', 'IREN', 12.63, 'Dec 31', 47.67, None, 'loss-making FY27', 100, 'FY28 revenue est. +211%; score capped'),
('SPCX', 'SpaceX', 152.34, 'Dec 31', 254.1, 49.15, 'forward P/E (StockAnalysis)', 100, 'TTM revenue up 129%; score capped'),
('DELL', 'Dell', 357.6, 'Dec 31', 474.65, 10.2, 'price / FY28 EPS est.', 21.8, 'FY28 revenue est.'),
('KO', 'Coca-Cola', 93.24, 'Dec 31', 101.04, 26.93, 'forward P/E (StockAnalysis)', -3.1, '2027 revenue est. (Nov); selling bottlers shrinks reported sales'),
('EQIX', 'Equinix', 1049.22, 'Dec 31', 1230.44, 55.49, 'forward P/E (StockAnalysis); a property trust, so P/E overstates the price', 11.4, '2027 revenue est.'),
]
rows=[]
# Moat score 0-100: how hard the business is to copy (Buffett-style). Judgment, reason shown.
MOAT={"MSFT":(90,"Wide: Windows, Office, Azure lock-in"),"GOOGL":(90,"Wide: Search, YouTube, Android"),
"AAPL":(90,"Wide: brand and device ecosystem"),"AMZN":(85,"Wide: AWS scale, logistics network"),
"NVDA":(90,"Wide: CUDA software lock-in"),"TSM":(95,"Wide: only maker of the most advanced chips"),
"ASML":(95,"Wide: only maker of EUV machines"),"AVGO":(75,"Narrow-wide: custom AI chips, networking"),
"META":(75,"Narrow-wide: 3B+ users, ad network"),"ARM":(75,"Narrow-wide: chip design standard"),
"ANET":(55,"Narrow: strong in AI networking, rivals exist"),"AMD":(55,"Narrow: No. 2 to Nvidia and Intel"),
"CRM":(55,"Narrow: sticky CRM software, AI threat"),"ORCL":(55,"Narrow: database lock-in; cloud is new"),
"PLTR":(55,"Narrow: sticky government contracts"),"ANT":(50,"Unclear: AI models compete closely"),
"MRVL":(45,"Narrow-none: customers can switch designs"),"VRT":(35,"Little: power gear others can make"),
"MU":(25,"None: memory is close to a commodity"),"CRWV":(15,"None: rents others' GPUs, price competition")}
# % below 52-week/record high (negative), with the high used. None = not found.
DD={"NVDA": (-45,"52-wk high $243.37"),"MSFT": (-18,"52-wk high $559.15"),"AAPL": (-7,"52-wk high $360.83"),"GOOGL": (-31,"52-wk high $408.61"),"AMZN": (-6,"52-wk high $287.20"),"META": (-10,"52-wk high $779.82"),"AVGO": (-22,"52-wk high $495.00"),"TSM": (-30,"52-wk high $487.47"),"ORCL": (-56,"52-wk high $250.25"),"ANT": (-11,"record $161.87"),"AMD": (-29,"52-wk high $658.52"),"MU": (-46,"52-wk high $1,255"),"ASML": (-32,"52-wk high $1,999.96"),"ARM": (-62,"52-wk high $452.70"),"MRVL": (-53,"52-wk high $329.88"),"PLTR": (-3,"52-wk high $216.19"),"CRWV": (-63,"52-wk high $138.25"),"VRT": (-54,"52-wk high $379.94"),"CRM": (-43,"52-wk high $268.27"),"ANET": (-4,"52-wk high $238.28")}
# Analyst target trend: over the past 30 days, did analysts raise (+1) or cut (-1) more price targets? 0 = mixed/none.
# Source: StockAnalysis ratings page (old -> new target). Dot and 4-point nudge only when raises and cuts differ by 2 or more.
TREND={'NVDA': (-1, '0 target raises, 5 cuts in 30 days'), 'MSFT': (0, '0 target raises, 1 cuts in 30 days'), 'AAPL': (0, '1 target raises, 0 cuts in 30 days'), 'GOOGL': (0, '1 target raises, 0 cuts in 30 days'), 'AMZN': (1, '2 target raises, 0 cuts in 30 days'), 'META': (-1, '0 target raises, 2 cuts in 30 days'), 'AVGO': (0, '2 target raises, 2 cuts in 30 days'), 'TSM': (0, '0 target raises, 0 cuts in 30 days'), 'ORCL': (-1, '0 target raises, 3 cuts in 30 days'), 'ANT': (0, '0 target raises, 0 cuts in 30 days'), 'AMD': (0, '1 target raises, 2 cuts in 30 days'), 'MU': (-1, '1 target raises, 3 cuts in 30 days'), 'ASML': (0, '0 target raises, 1 cuts in 30 days'), 'ARM': (0, '0 target raises, 1 cuts in 30 days'), 'MRVL': (0, '2 target raises, 3 cuts in 30 days'), 'PLTR': (0, '0 target raises, 1 cuts in 30 days'), 'CRWV': (0, '1 target raises, 2 cuts in 30 days'), 'VRT': (-1, '0 target raises, 6 cuts in 30 days'), 'CRM': (-1, '0 target raises, 3 cuts in 30 days'), 'ANET': (0, '0 target raises, 0 cuts in 30 days')}
# SURVIVOR: could the company come through a long crash? 0-100, judged from: how spread out sales are
# (business lines and customers), cash versus debt, how much revenue repeats every year, and whether it has
# reinvented itself before. 25% of the 10-year score, 10% of the 5-year. Change only on a real structural change.
SURV={"MSFT":(95,"Many businesses, lots of cash, mostly repeat subscriptions"),"GOOGL":(90,"Huge cash pile; ads, cloud, YouTube, Android"),
"AAPL":(88,"Cash-rich, loyal users, growing services income"),"AMZN":(88,"Shops, cloud and ads; survived the dot-com crash"),
"TSM":(85,"Essential maker of chips, net cash; Taiwan risk"),"ASML":(78,"Only maker of top chip machines, net cash; orders swing"),
"NVDA":(75,"Big net cash, reinvented from games to AI; now mostly AI"),"META":(75,"Cash-rich ads giant, but mostly one business"),
"AVGO":(72,"Many chip lines plus VMware software; carries debt"),"CRM":(70,"Repeat subscriptions, cash; one main market"),
"AMD":(65,"Net cash, CPUs and GPUs; has turned itself around before"),"ARM":(65,"Repeat royalties, little debt; small and SoftBank-owned"),
"ANET":(65,"Net cash; few big customers"),"PLTR":(60,"Net cash, sticky government deals; one main product"),
"ORCL":(55,"Repeat database income, but heavy new debt for AI data centres"),"VRT":(50,"Cyclical power gear, some debt"),
"ANT":(45,"Young, spends heavily on computing; few products"),"MU":(45,"Memory prices boom and bust"),
"MRVL":(45,"Some debt, a few big customers"),"CRWV":(15,"Heavy debt, losing money, few customers")}
# ROLE (Bezos's "industrial bubble" idea): if AI gets cheap after a boom, the users of AI tend to win and builders
# on borrowed money get hurt. User = mainly buys/uses AI on top of a profitable business (+5 to survivor);
# Both = builds AI capacity and uses it (0); Builder = mainly sells chips, gear or capacity for AI (-5).
ROLE={"AAPL":"User","META":"User","CRM":"User","PLTR":"User","MSFT":"Both","GOOGL":"Both","AMZN":"Both","ANT":"Both",
"NVDA":"Builder","AMD":"Builder","AVGO":"Builder","TSM":"Builder","MU":"Builder","ASML":"Builder","ARM":"Builder",
"MRVL":"Builder","ANET":"Builder","VRT":"Builder","CRWV":"Builder","ORCL":"Builder"}
RADJ={"User":5,"Both":0,"Builder":-5}
RISK.update({"DELL":(55,"Thin AI-server margins; memory costs; customer concentration"),"SPCX":(45,"Loss-making after AI spending; Musk holds ~82% of votes; rich valuation"),"IREN":(25,"Loss-making; shares down 83% from high; big build-out to fund")})
MOAT.update({"DELL":(40,"Narrow: scale and enterprise ties, but rivals build similar servers"),"SPCX":(85,"Wide: cheapest reusable launch, Starlink network"),"IREN":(25,"Some: owns grid-connected power sites")})
DD.update({"DELL":(-40,"52-wk high $595.51"),"SPCX": (-32,"52-wk high $225.64"),"IREN": (-82,"52-wk high $70.71")})
TREND.update({"DELL":(0,"1 target raises, 0 cuts in 30 days"),"SPCX":(1,"2 target raises, 0 cuts in 30 days"),"IREN":(-1,"0 target raises, 2 cuts in 30 days")})
SURV.update({"DELL":(60,"PCs plus servers and storage; has reinvented itself before; some debt"),"SPCX":(60,"Launch and Starlink cash flows; heavy spending, one controlling owner"),"IREN":(30,"Owns power and land; loss-making, heavy spending")})
ROLE.update({"DELL":"Builder","SPCX":"Both","IREN":"Builder"})
# Added 28 Dec 2026 (owner request): Coca-Cola and Equinix.
RISK.update({"KO":(75,"IRS tax case on appeal: about $14B more if it loses; slow growth"),"EQIX":(55,"About $22B debt; building spend rising to $5-7B a year")})
MOAT.update({"KO":(90,"Wide: global brand and distribution"),"EQIX":(70,"Narrow-wide: customers connect to each other inside its data centres")})
DD.update({"KO": (-7,"52-wk high $100.56"),"EQIX": (-7,"52-wk high $1,128.68")})
TREND.update({"KO":(0,"not yet fully counted"),"EQIX":(0,"not yet fully counted")})
SURV.update({"KO":(88,"Everyday product, steady cash, over a century old; little exposure to AI"),"EQIX":(65,"Repeat rental income from many customers; heavy debt")})
ROLE.update({"KO":"User","EQIX":"Builder"})
# PRIVATE WATCH (optional): the owner may follow extra stocks that must never appear in this public repository. If the
# environment variable PRIVATE_WATCH names a JSON file (a list of rows shaped like watch.json's rows), they are scored the same
# way but written only to watch_private.json. watch.json, today.json and history stay public-only.
import os
PW=json.load(open(os.environ["PRIVATE_WATCH"])) if os.environ.get("PRIVATE_WATCH") else []
PT={r["ticker"] for r in PW}
for r in PW:
    t=r["ticker"]; W.append((t,r["name"],r["price"],r["asof"],r["target"],r["pe"],r["pe_note"],r["growth"],r["growth_note"]))
    RISK[t]=(r["safety"],r["risk_note"]); MOAT[t]=(r["moat"],r["moat_note"]); DD[t]=(r["down_from_high"],r["high_note"])
    TREND[t]=(r["trend"],r["trend_note"]); ROLE[t]=r["role"]; SURV[t]=(r["survivor"]-RADJ[r["role"]],r["survivor_note"])
for t,n,p,d,tg,pe,pen,g,gn in S+W:
    up=(tg/p-1)*100
    us=clamp(up/80)*100
    vs=0 if pe is None else clamp((40-pe)/30)*100
    gs=clamp(g/60)*100
    rk,rr=RISK[t]
    mo,mn=MOAT[t]
    dd,ddn=DD.get(t,(None,"not found"))
    rows.append(dict(down_from_high=dd,high_note=ddn,moat=mo,moat_note=mn,safety=rk,risk_note=rr,ticker=t,name=n,price=p,asof=d,target=tg,upside=round(up,1),pe=pe,pe_note=pen,growth=g,growth_note=gn,
      upside_score=round(us),value_score=round(vs),growth_score=round(gs),
      trend=TREND.get(t,(0,""))[0],trend_note=TREND.get(t,(0,""))[1],
      score_1y=round(min(100,max(0,0.35*us+0.2*vs+0.15*rk+0.3*mo+4*TREND.get(t,(0,""))[0]))),survivor=max(0,min(100,SURV[t][0]+RADJ[ROLE[t]])),survivor_note=SURV[t][1],role=ROLE[t],
      score_5y=round(0.3*gs+0.2*vs+0.1*rk+0.3*mo+0.1*max(0,min(100,SURV[t][0]+RADJ[ROLE[t]]))),score_10y=round(0.35*mo+0.15*gs+0.1*vs+0.15*rk+0.25*max(0,min(100,SURV[t][0]+RADJ[ROLE[t]])))))
# --- Model weights live in model/weights.json (the self-learning engine edits that file, never this one). ---
import os
_wp=os.environ.get("WEIGHTS") or os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","model","weights.json")
if os.path.exists(_wp):
    MW=json.load(open(_wp))
    _bp=os.path.join(os.path.dirname(os.path.abspath(_wp)),"buffett.json")
    _bj=json.load(open(_bp)) if os.path.exists(_bp) else {}
    BUF=_bj.get("scores",{}); BPUB=_bj.get("public",{})
    _sh=MW.get("upside_shrink",1.0)
    for x in rows:
        _f={"upside_score":clamp((x["target"]/x["price"]-1)*100*_sh/80)*100,
            "value_score":0 if x["pe"] is None else clamp((40-x["pe"])/30)*100,
            "growth_score":clamp(x["growth"]/60)*100,"safety":x["safety"],"moat":x["moat"],"survivor":x["survivor"],"buffett":(lambda o,pb,sh:o if pb is None else sh*o+(1-sh)*pb)(BUF.get(x["ticker"],{}).get("score",50),BPUB.get(x["ticker"],{}).get("score") if x["ticker"] in BUF else None,MW.get("buffett_blend",{}).get("owner_share",1.0))}
        x["buffett"]=round(_f["buffett"]); x["buffett_set"]=x["ticker"] in BUF
        x["buffett_by"]="owner" if BUF.get(x["ticker"],{}).get("source")=="owner" else ("claude" if x["ticker"] in BUF else None)
        x["buffett_owner"]=BUF[x["ticker"]]["score"] if x["buffett_by"]=="owner" else None; x["buffett_public"]=BPUB.get(x["ticker"],{}).get("score",50)
        x["outside_circle"]=bool(BUF.get(x["ticker"],{}).get("understand",5)<=2)
        x["upside_score"]=round(_f["upside_score"])
        for k,ws in MW["lists"].items():
            v=sum(w*_f[f] for f,w in ws.items())+MW.get("trend_points",{}).get(k,0)*x["trend"]
            x[k]=round(min(100,max(0,v)))
    print("weights", _wp, "version", MW.get("version"))
# --- Best-estimate yearly share return over 5 and 10 years (model/weights.json return_model) ---
_rm=(json.load(open(_wp)).get("return_model") if os.path.exists(_wp) else None) or {}
def _ret(x,N):
    if not _rm or x.get("pe") is None or x["pe"]<=0: return None
    g=min(x["growth"],_rm["growth_cap"])/100*_rm.get("growth_haircut",1); lg=_rm["long_growth"]/100
    fade=_rm["fade_base"]+_rm["fade_per_moat"]*x["moat"]/100
    m=1.0
    for _ in range(N):
        m*=1+g; g=lg+(g-lg)*fade
    fair=_rm["fair_pe_base"]+_rm["fair_pe_per_moat"]*x["moat"]
    if x["moat"]<_rm.get("cyclical_moat_below",0): fair=min(fair,x["pe"])
    pe_end=x["pe"]+_rm["pe_pull"][str(N)]*(fair-x["pe"])
    return round(((m*pe_end/x["pe"])**(1/N)-1)*100,1)
for x in rows:
    x["ret_5y"]=_ret(x,5); x["ret_10y"]=_ret(x,10)
WT={w[0] for w in W}
watch=[x for x in rows if x["ticker"] in WT]; rows=[x for x in rows if x["ticker"] not in WT]
for x in watch:
    for k,rk_ in (("score_1y","rank_1y"),("score_5y","rank_5y"),("score_10y","rank_10y")):
        x[rk_]=1+sum(1 for y in rows if y[k]>x[k])
    x["mixed"]=round(0.6*(x["score_1y"]+x["score_5y"]+x["score_10y"])/3+0.2*x["moat"]+0.2*x["survivor"])
if PT: json.dump({"rows":watch,"meta":[]},open("watch_private.json","w"),indent=1)
watch=[x for x in watch if x["ticker"] not in PT]
json.dump({"rows":watch,"meta":[{"label":"About","value":"Watch list (stocks outside the 20): scored with score.py's formulas; rank = place it would take in each list of the 20 (out of 21)."}]},open("watch.json","w"),indent=1)
for k in ("score_1y","score_5y","score_10y"):
    r=sorted(rows,key=lambda x:-x[k]); print(k,[(x['ticker'],x[k]) for x in r])
import datetime
code=open(__file__).read()
json.dump({"rows":rows,"meta":[{"label":"score.py","value":code,"type":"code","lang":"python"},{"label":"Inputs","value":"Prices: Dec 31, 2026 closes (US markets closed Jan 1), checked on StockAnalysis, Massive and Yahoo; MU, ARM, MRVL, PLTR, VRT, CRM, ANET, KO, EQIX and DELL corrected to official closes. Analyst targets, target-trend counts and growth estimates kept from Dec 30-31 (StockAnalysis fetches were rate-limited; NVDA and DELL ratings rechecked). Forward P/E scaled by the price change. 52-week highs unchanged."}]},open("today.json","w"),indent=1)
hist=[]
for k,h in (("score_1y","1-year"),("score_5y","5-year"),("score_10y","10-year")):
    for i,x in enumerate(sorted(rows,key=lambda x:-x[k])):
        hist.append({"date":"2027-01-02","horizon":h,"rank":i+1,"ticker":x["ticker"],"score":x[k],"price":x["price"]})
json.dump(hist,open("history.json","w"),indent=1)
