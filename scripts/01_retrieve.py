"""Retrieve records from OpenAlex, Semantic Scholar, Crossref and arXiv.
Run date is written to data/raw/search_log.json."""
import requests, json, time, datetime, re, xml.etree.ElementTree as ET
OUT="data/raw/"
log={"run_utc":datetime.datetime.now(datetime.UTC).isoformat(),"sources":{}}
LLM_TERMS=['"large language model"','"large language models"','LLM','LLMs','"generative AI"','"generative artificial intelligence"','ChatGPT','GPT-4']
GOV_TERMS=['"government"','"public sector"','"public administration"','"e-government"','"public service"','"public services"']
llm="("+" OR ".join(LLM_TERMS)+")"; gov="("+" OR ".join(GOV_TERMS)+")"

def openalex():
    f=f"title.search:{llm},title.search:{gov},from_publication_date:2020-01-01,to_publication_date:2026-12-31"
    recs=[];page=1;cursor=1
    while cursor:
        r=requests.get("https://api.openalex.org/works",params={"filter":f,"per-page":200,"page":page,"mailto":"kalmiani@hct.ac.ae"}).json()
        page+=1
        if "results" not in r: print(r); break
        for w in r["results"]:
            ab=None
            if w.get("abstract_inverted_index"):
                pos={}
                for k,v in w["abstract_inverted_index"].items():
                    for p in v: pos[p]=k
                ab=" ".join(pos[i] for i in sorted(pos))
            loc=(w.get("primary_location") or {}).get("source") or {}
            recs.append({"source":"OpenAlex","id":w["id"],"doi":(w.get("doi") or "").replace("https://doi.org/",""),
              "title":w.get("title"),"year":w.get("publication_year"),"venue":loc.get("display_name"),
              "type":w.get("type"),"language":w.get("language"),"abstract":ab,
              "authors":"; ".join(a["author"]["display_name"] for a in w.get("authorships",[])[:20]),
              "countries":";".join(sorted({c for a in w.get("authorships",[]) for c in a.get("countries",[])})),
              "cited_by":w.get("cited_by_count")})
        cursor=len(recs)<r["meta"]["count"]
        if not r["results"]: break
    log["sources"]["OpenAlex"]={"endpoint":"https://api.openalex.org/works","filter":f,"n":len(recs)}
    return recs

def s2():
    q='("large language model" | "large language models" | LLM | LLMs | "generative AI" | "generative artificial intelligence" | ChatGPT | GPT-4) + (government | "public sector" | "public administration" | "e-government" | "public service" | "public services")'
    recs=[];token=None
    while True:
        p={"query":q,"year":"2020-2026","fields":"title,abstract,year,venue,externalIds,publicationTypes,authors,citationCount"}
        if token:p["token"]=token
        for i in range(8):
            r=requests.get("https://api.semanticscholar.org/graph/v1/paper/search/bulk",params=p)
            if r.status_code==200:break
            time.sleep(5*(i+1))
        j=r.json()
        for w in j.get("data",[]):
            recs.append({"source":"SemanticScholar","id":w["paperId"],"doi":(w.get("externalIds") or {}).get("DOI") or "",
              "arxiv":(w.get("externalIds") or {}).get("ArXiv") or "",
              "title":w.get("title"),"year":w.get("year"),"venue":w.get("venue"),"type":";".join(w.get("publicationTypes") or []),
              "abstract":w.get("abstract"),"authors":"; ".join(a["name"] for a in (w.get("authors") or [])[:20]),"cited_by":w.get("citationCount")})
        token=j.get("token")
        print("s2",len(recs),j.get("total"))
        if not token or len(recs)>=20000:break
        time.sleep(1.5)
    log["sources"]["SemanticScholar"]={"endpoint":"/graph/v1/paper/search/bulk","query":q,"year":"2020-2026","n_retrieved":len(recs),"total_reported":j.get("total")}
    return recs

def crossref():
    recs=[]
    queries=["large language model government","large language models public sector","generative AI government","generative AI public sector","ChatGPT government","ChatGPT public administration","LLM public administration","generative artificial intelligence public services"]
    for q in queries:
        cur="*";got=0
        while cur and got<1000:
            for i in range(6):
                rr=requests.get("https://api.crossref.org/works",params={"query.bibliographic":q,"sort":"relevance","filter":"from-pub-date:2020-01-01,until-pub-date:2026-12-31","rows":200,"offset":got,"mailto":"kalmiani@hct.ac.ae","select":"DOI,title,issued,container-title,type,abstract,author"},timeout=60)
                if rr.status_code==200: break
                time.sleep(5*(i+1))
            r=rr.json()["message"]
            for w in r["items"]:
                t=(w.get("title") or [""])[0]
                y=(w.get("issued",{}).get("date-parts") or [[None]])[0][0]
                ab=re.sub("<[^>]+>"," ",w.get("abstract") or "") or None
                recs.append({"source":"Crossref","id":w["DOI"],"doi":w["DOI"],"title":t,"year":y,"venue":(w.get("container-title") or [""])[0],
                  "type":w.get("type"),"abstract":ab,"authors":"; ".join((a.get("given","")+" "+a.get("family","")).strip() for a in (w.get("author") or [])[:20]),"crossref_query":q})
            got+=len(r["items"]); cur=1 if r["items"] else None
    log["sources"]["Crossref"]={"endpoint":"https://api.crossref.org/works","param":"query.bibliographic, sort=relevance, offset paging, first 1000 per query","queries":queries,"filter":"from-pub-date:2020-01-01,until-pub-date:2026-12-31","n":len(recs)}
    return recs

def arxiv():
    a='(ti:"large language model" OR ti:"large language models" OR ti:LLM OR ti:LLMs OR ti:"generative AI" OR ti:ChatGPT OR ti:"GPT-4")'
    b='(ti:government OR ti:"public sector" OR ti:"public administration" OR ti:"e-government" OR ti:"public service" OR ti:"public services")'
    q=a+" AND "+b; recs=[]; start=0
    ns={"a":"http://www.w3.org/2005/Atom","x":"http://arxiv.org/schemas/atom"}
    while True:
        r=requests.get("https://export.arxiv.org/api/query",params={"search_query":q,"start":start,"max_results":200})
        root=ET.fromstring(r.content); es=root.findall("a:entry",ns)
        for e in es:
            aid=e.find("a:id",ns).text.split("/abs/")[-1]
            d=e.find("x:doi",ns)
            recs.append({"source":"arXiv","id":aid,"arxiv":re.sub("v\\d+$","",aid),"doi":d.text if d is not None else "",
              "title":" ".join(e.find("a:title",ns).text.split()),"year":int(e.find("a:published",ns).text[:4]),
              "venue":"arXiv","type":"preprint","abstract":" ".join(e.find("a:summary",ns).text.split()),
              "authors":"; ".join(x.find("a:name",ns).text for x in e.findall("a:author",ns))})
        if len(es)<200:break
        start+=200; time.sleep(3)
    log["sources"]["arXiv"]={"endpoint":"https://export.arxiv.org/api/query","search_query":q,"n":len(recs)}
    return recs

import sys
sel=sys.argv[1:] or ["openalex","arxiv","crossref","s2"]
for name,fn in [(n,f) for n,f in [("openalex",openalex),("arxiv",arxiv),("crossref",crossref),("s2",s2)] if n in sel]:
    try:
        recs=fn(); json.dump(recs,open(OUT+name+".json","w"),indent=0); print(name,len(recs))
    except Exception as ex:
        print("FAIL",name,ex); log["sources"][name]={"error":str(ex)}
json.dump(log,open(OUT+"search_log_"+"_".join(sel)+".json","w"),indent=2)
