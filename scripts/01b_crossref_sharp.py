"""Sharper Crossref retrieval: title-field queries for every LLM-term x government-term pair."""
import requests,time,json,re,datetime,itertools
L=["large language model","large language models","generative AI","generative artificial intelligence","ChatGPT","LLM"]
G=["government","public sector","public administration","e-government","public service"]
recs=[];log={"run_utc":datetime.datetime.now(datetime.UTC).isoformat(),"queries":[]}
for l,g in itertools.product(L,G):
    q=f"{l} {g}";n=0
    for off in (0,200):
        for i in range(6):
            try:
                r=requests.get("https://api.crossref.org/works",params={"query.title":q,"sort":"relevance","filter":"from-pub-date:2020-01-01,until-pub-date:2026-12-31","rows":200,"offset":off,"mailto":"kalmiani@hct.ac.ae","select":"DOI,title,issued,container-title,type,abstract,author"},timeout=60)
                if r.status_code==200:break
            except Exception: pass
            time.sleep(4*(i+1))
        for w in r.json()["message"]["items"]:
            t=(w.get("title") or [""])[0]; y=(w.get("issued",{}).get("date-parts") or [[None]])[0][0]
            recs.append({"source":"Crossref","id":w["DOI"],"doi":w["DOI"],"title":t,"year":y,"venue":(w.get("container-title") or [""])[0],"type":w.get("type"),
              "abstract":re.sub("<[^>]+>"," ",w.get("abstract") or "") or None,"authors":"; ".join((a.get("given","")+" "+a.get("family","")).strip() for a in (w.get("author") or [])[:20]),"crossref_query":q})
            n+=1
    log["queries"].append({"query.title":q,"n":n})
log["n"]=len(recs)
json.dump(recs,open("data/raw/crossref_v2_title.json","w")); json.dump(log,open("data/raw/search_log_crossref_v2.json","w"),indent=1); print(len(recs))
