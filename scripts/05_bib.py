import pandas as pd, re
e=pd.read_csv("data/extraction_sheet.csv")
def esc(s): 
    s=str(s); s=s.replace("\\","").replace("&","\\&").replace("%","\\%").replace("#","\\#").replace("_","\\_").replace("$","\\$")
    return re.sub(r"[^\x00-\x7F\u00C0-\u017F]","",s)
out=[];keys=[]
for _,r in e.iterrows():
    k="inc"+r.study_id
    au=" and ".join("{"+a.strip().replace(",","")+"}" if "," in a else a.strip() for a in str(r.authors).split(";")[:8] if a.strip() and a.strip()!="nan") or "Anonymous"
    if len(str(r.authors).split(";"))>8: au+=" and others"
    doi=str(r.doi) if isinstance(r.doi,str) and r.doi else ""
    if doi: url="https://doi.org/"+doi
    elif isinstance(r.arxiv,str) and r.arxiv: url="https://arxiv.org/abs/"+r.arxiv
    elif r.source=="SemanticScholar": url="https://www.semanticscholar.org/paper/"+str(r.id)
    elif r.source=="OpenAlex": url=str(r.id)
    else: url=str(r.id)
    e.loc[_,"verified_link"]=url
    venue=esc(r.venue) if isinstance(r.venue,str) and r.venue else "Indexed record"
    out.append(f"@misc{{{k},\n  author={{{esc(au)}}},\n  title={{{{{esc(r.title)}}}}},\n  howpublished={{{venue}}},\n  year={{{int(r.year)}}},\n"+(f"  doi={{{esc(doi)}}},\n" if doi else "")+f"  url={{{url}}}\n}}\n")
open("tex/included.bib","w").write("\n".join(out))
e.to_csv("data/extraction_sheet.csv",index=False)
print(len(out), (e.verified_link.str.contains("doi.org")).sum())
