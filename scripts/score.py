import json
clamp=lambda x:max(0,min(1,x))
S=[
# ticker,name,price,asof,target,pe,pe_note,growth,growth_note
('NVDA', 'Nvidia', 141.85, 'Dec 28', 233.39, 9.83, 'forward P/E (StockAnalysis)', 69, 'FY28 revenue consensus'),
('MSFT', 'Microsoft', 463.73, 'Dec 28', 635.32, 19.28, 'price / FY27 EPS est.', 19, 'FY27 revenue est.'),
('AAPL', 'Apple', 343.76, 'Dec 28', 350.33, 36.5, 'price / FY27 EPS est.', 8.5, 'Dec-qtr revenue guide midpoint'),
('GOOGL', 'Alphabet', 290.16, 'Dec 28', 393.44, 18.82, 'price / 2027 EPS est.', 27, '2027 revenue est.'),
('AMZN', 'Amazon', 274.04, 'Dec 28', 327.2, 25.58, 'price / 2027 EPS est.', 16, '2027 revenue est.'),
('META', 'Meta', 729.11, 'Dec 28', 840.88, 20.48, 'price / 2027 EPS est.', 23, '2027 revenue (JPMorgan)'),
('AVGO', 'Broadcom', 404.12, 'Dec 28', 502.07, 20.46, 'forward P/E', 100, 'next-qtr revenue guide'),
('TSM', 'TSMC', 348.03, 'Dec 28', 592.09, 14.6, 'price / 2027 EPS est.', 51, 'recent revenue growth'),
('ORCL', 'Oracle', 117.71, 'Dec 28', 204.25, 14.51, 'price / (latest-qtr EPS x4)', 38, 'next-qtr revenue guide'),
('ANT', 'Anthropic', 154.16, 'Dec 28', 149.08, None, 'loss-making: no P/E', 149, '2027 revenue est.'),
('AMD', 'AMD', 484.13, 'Dec 28', 643.33, 27.37, 'price / 2027 EPS est.', 84, '2027 revenue consensus'),
('MU', 'Micron', 746.26, 'Dec 28', 1287.37, 4.32, 'price / FY27 EPS est.', 107, 'FY27 revenue consensus'),
('ASML', 'ASML', 1402.09, 'Dec 28', 1965.14, 25.03, 'est. from 2027 profit forecast', 29.7, '2027 sales est.'),
('ARM', 'Arm', 187.12, 'Dec 28', 264.9, 62.28, 'price / FY28 EPS est.', 37, 'FY28 revenue est.'),
('MRVL', 'Marvell', 161.91, 'Dec 28', 254.86, 21.52, 'forward P/E', 80, 'FY28 company guide'),
('PLTR', 'Palantir', 206.82, 'Dec 28', 224.84, 74.72, 'forward P/E', 96, 'latest-quarter growth'),
('CRWV', 'CoreWeave', 57.79, 'Dec 28', 105.68, None, 'loss-making: no P/E', 86, 'avg/yr 2026-28 est.'),
('VRT', 'Vertiv', 187.57, 'Dec 28', 306.89, 26.18, 'price / 2026 EPS guide', 61, 'latest-quarter growth'),
('CRM', 'Salesforce', 156.03, 'Dec 28', 244.93, 10.36, 'forward P/E', 8, 'guided floor ~8%'),
('ANET', 'Arista', 234.69, 'Dec 28', 249.65, 38.82, 'price / 2027 EPS est.', 39, '2027 company guide'),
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
('IREN', 'IREN', 13.97, 'Dec 28', 48.15, None, 'loss-making FY27', 100, 'FY28 revenue est. +211%; score capped'),
('SPCX', 'SpaceX', 154.47, 'Dec 28', 254.1, 49.84, 'forward P/E (StockAnalysis)', 100, 'TTM revenue up 129%; score capped'),
('KO', 'Coca-Cola', 94.86, 'Dec 28', 101.04, 27.4, 'forward P/E (StockAnalysis)', -3.1, '2027 revenue est. (Nov); selling bottlers shrinks reported sales'),
('EQIX', 'Equinix', 1077.68, 'Dec 28', 1230.44, 56.99, 'forward P/E (StockAnalysis); a property trust, so P/E overstates the price', 11.4, '2027 revenue est.'),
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
DD={"NVDA": (-42,"52-wk high $243.37"),"MSFT": (-17,"52-wk high $559.15"),"AAPL": (-5,"52-wk high $360.83"),"GOOGL": (-29,"52-wk high $408.61"),"AMZN": (-5,"52-wk high $287.20"),"META": (-7,"52-wk high $779.82"),"AVGO": (-18,"52-wk high $495.00"),"TSM": (-29,"52-wk high $487.47"),"ORCL": (-53,"52-wk high $250.25"),"ANT": (-5,"record $161.87"),"AMD": (-26,"52-wk high $658.52"),"MU": (-41,"52-wk high $1,255"),"ASML": (-30,"52-wk high $1,999.96"),"ARM": (-59,"52-wk high $452.70"),"MRVL": (-51,"52-wk high $329.88"),"PLTR": (-3,"52-wk high $212.94"),"CRWV": (-58,"52-wk high $138.25"),"VRT": (-51,"52-wk high $379.94"),"CRM": (-42,"52-wk high $269.11"),"ANET": (0,"52-wk high $234.69 (new high Dec 28)")}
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
RISK.update({"SPCX":(45,"Loss-making after AI spending; Musk holds ~82% of votes; rich valuation"),"IREN":(25,"Loss-making; shares down 83% from high; big build-out to fund")})
MOAT.update({"SPCX":(85,"Wide: cheapest reusable launch, Starlink network"),"IREN":(25,"Some: owns grid-connected power sites")})
DD.update({"SPCX":(-32,"52-wk high $225.64"),"IREN":(-80,"52-wk high $70.71")})
TREND.update({"SPCX":(1,"2 target raises, 0 cuts in 30 days"),"IREN":(-1,"0 target raises, 2 cuts in 30 days")})
SURV.update({"SPCX":(60,"Launch and Starlink cash flows; heavy spending, one controlling owner"),"IREN":(30,"Owns power and land; loss-making, heavy spending")})
ROLE.update({"SPCX":"Both","IREN":"Builder"})
# Added 28 Dec 2026 (owner request): Coca-Cola and Equinix.
RISK.update({"KO":(75,"IRS tax case on appeal: about $14B more if it loses; slow growth"),"EQIX":(55,"About $22B debt; building spend rising to $5-7B a year")})
MOAT.update({"KO":(90,"Wide: global brand and distribution"),"EQIX":(70,"Narrow-wide: customers connect to each other inside its data centres")})
DD.update({"KO":(-6,"52-wk high $100.56"),"EQIX":(-5,"52-wk high $1,128.68")})
TREND.update({"KO":(0,"not yet fully counted"),"EQIX":(0,"not yet fully counted")})
SURV.update({"KO":(88,"Everyday product, steady cash, over a century old; little exposure to AI"),"EQIX":(65,"Repeat rental income from many customers; heavy debt")})
ROLE.update({"KO":"User","EQIX":"Builder"})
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
json.dump({"rows":watch,"meta":[{"label":"About","value":"Watch list (stocks outside the 20): scored with score.py's formulas; rank = place it would take in each list of the 20 (out of 21)."}]},open("watch.json","w"),indent=1)
for k in ("score_1y","score_5y","score_10y"):
    r=sorted(rows,key=lambda x:-x[k]); print(k,[(x['ticker'],x[k]) for x in r])
import datetime
code=open(__file__).read()
json.dump({"rows":rows,"meta":[{"label":"score.py","value":code,"type":"code","lang":"python"},{"label":"Inputs","value":"Prices: Dec 28, 2026 closes (StockAnalysis for NVDA, MSFT, AAPL, GOOGL, AVGO, ANT; Yahoo Finance for AMZN, META, TSM, ORCL, SPY; CompaniesMarketCap for the rest). Analyst targets rechecked Dec 28 for NVDA, MSFT, AAPL, GOOGL (now $393.44), AMZN, META, AVGO, TSM, ORCL, ANT; others kept from Dec 26 or earlier. Forward P/E fresh for NVDA and AVGO, others scaled by the price change. Target-trend counts kept from Dec 26-28 (ratings pages could not be read: fetch limits). Growth estimates kept from earlier days."}]},open("today.json","w"),indent=1)
hist=[]
for k,h in (("score_1y","1-year"),("score_5y","5-year"),("score_10y","10-year")):
    for i,x in enumerate(sorted(rows,key=lambda x:-x[k])):
        hist.append({"date":"2026-12-29","horizon":h,"rank":i+1,"ticker":x["ticker"],"score":x[k],"price":x["price"]})
json.dump(hist,open("history.json","w"),indent=1)
