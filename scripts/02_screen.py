"""Deduplicate, apply automation title rule, and title/abstract screening rules.
All decisions are written with a reason code to data/screening_decisions.csv."""
import json, re, pandas as pd, unicodedata
R="data/raw/"
recs=[]
for f in ["openalex","s2","crossref_v1_bibliographic","crossref_v2_title","arxiv"]:
    try: recs+=json.load(open(R+f+".json"))
    except FileNotFoundError: print("missing",f)
df=pd.DataFrame(recs)
df["title"]=df["title"].fillna("").astype(str)
n_by_source=df.groupby("source").size().to_dict()
LLM=re.compile(r"large language model|\bllms?\b|generative (ai|artificial intelligence)|chatgpt|\bgpt-?4|\bgpt\b|genai|foundation model",re.I)
GOV=re.compile(r"government|public sector|public administration|e-government|egovernment|public service|civil serv|municipal|public agenc|public governance",re.I)
df["auto_title_rule"]=df["title"].apply(lambda t: bool(LLM.search(t) and GOV.search(t)))
def norm(t): 
    t=unicodedata.normalize("NFKD",t.lower()); return re.sub(r"[^a-z0-9]","",t)[:120]
df["doi"]=df["doi"].fillna("").str.lower().str.strip()
df["arxiv"]=df.get("arxiv",pd.Series([""]*len(df))).fillna("")
df["ntitle"]=df["title"].apply(norm)
df["year"]=pd.to_numeric(df["year"],errors="coerce")
df["out_of_range"]=~df["year"].between(2020,2026)
# automation exclusion
auto_excl=df[~df.auto_title_rule | df.out_of_range]
kept=df[df.auto_title_rule & ~df.out_of_range].copy()
# dedup: merge by DOI, then by normalised title; keep richest record (abstract present, OpenAlex first)
pri={"OpenAlex":0,"SemanticScholar":1,"Crossref":2,"arXiv":3}
kept["has_ab"]=kept["abstract"].fillna("").str.len()>100
kept["pri"]=kept["source"].map(pri)
kept=kept.sort_values(["has_ab","pri"],ascending=[False,True])
kept["key"]=kept["ntitle"]
before=len(kept)
# fill abstract from duplicates
abmap=kept[kept.has_ab].groupby("key")["abstract"].first()
srcmap=kept.groupby("key")["source"].apply(lambda s:";".join(sorted(set(s))))
doimap=kept[kept.doi!=""].groupby("key")["doi"].first()
cmap=kept[kept.get("countries").fillna("")!=""].groupby("key")["countries"].first() if "countries" in kept else {}
uniq=kept.drop_duplicates("key").copy()
uniq=uniq[~((uniq.doi!="")&uniq.duplicated("doi"))]
uniq["abstract"]=uniq["key"].map(abmap).fillna(uniq["abstract"])
uniq["found_in"]=uniq["key"].map(srcmap); uniq["doi"]=uniq["key"].map(doimap).fillna(uniq["doi"])
uniq["countries"]=uniq["key"].map(cmap).fillna("")
n_dups=before-len(uniq)
# ---- title/abstract screening rules (applied in order) ----
EDIT=re.compile(r"^(editorial|correction|erratum|retract|front matter|preface|call for papers|book review)|table of contents|^index$",re.I)
REVIEW=re.compile(r"systematic (literature )?review|scoping review|literature review|bibliometric|meta-analys|a review of|state of the art review|\bsurvey of\b|review and research agenda|mapping study|narrative review",re.I)
USE=re.compile(r"public servant|civil servant|government (agenc|service|employee|official|organi[sz]ation|work|department|entit|use|deploy|adopt|operation|document|website|portal)|public (agenc|service|administration|sector organi|official|employee|organi[sz]ation|manager)|municipal|ministry|e-government|citizen|agency|agencies|policy[- ]?mak|legislat|public procurement|tax|court|police|social (welfare|security|benefit)|public sector",re.I)
REGONLY=re.compile(r"regulat(e|ing|ion) (of )?(generative|ai|llm|large)|ai act|governance of (generative )?ai|national ai strateg",re.I)
EDU=re.compile(r"\b(student|students|higher education|university teaching|classroom|curriculum|learners?)\b",re.I)
CLIN=re.compile(r"\b(patient|patients|clinical|diagnos|hospital)\b",re.I)
NONEN=re.compile(r"[\u0400-\u04FF\u4E00-\u9FFF\u3040-\u30FF\uAC00-\uD7AF]")
def decide(r):
    t=r.title; ab=r.abstract if isinstance(r.abstract,str) else ""
    txt=t+" "+ab
    if EDIT.search(t) or re.search(r"^review for|^dataset|data and code|research log|teaching case|^supplementary",t,re.I) or str(r.get("type","")).lower() in ("dataset","peer-review","component","journal-issue","Dataset"): return "exclude","E1_non_research_item"
    if len(ab)<100: return "exclude","E2_no_abstract"
    if NONEN.search(txt) or (isinstance(r.get("language"),str) and r.get("language") not in ("en","")): return "exclude","E3_non_english"
    if REVIEW.search(txt[:400]) or re.search(r"(this|the present|our) (narrative |systematic |scoping |integrative |critical |literature )+review|we (systematically )?review (the|\d+)|critically synthesi[sz]es (\w+ ){0,3}(peer-reviewed|published|articles|studies)",ab,re.I) or "review" in str(r.get("type","")).lower(): return "exclude","E4_secondary_study"
    if not USE.search(txt): return "exclude","E5_no_government_use_context"
    if REGONLY.search(t) and not re.search(r"public servant|civil servant|agenc|deploy|use case|chatbot|citizen",ab,re.I): return "exclude","E6_ai_regulation_not_government_use"
    if len(EDU.findall(txt))>=3 and not re.search(r"public servant|civil servant|government agenc",txt,re.I): return "exclude","E7_education_domain"
    if len(CLIN.findall(txt))>=3: return "exclude","E8_clinical_domain"
    return "include_ta",""
d=uniq.apply(lambda r: pd.Series(decide(r),index=["ta_decision","ta_reason"]),axis=1)
uniq=pd.concat([uniq,d],axis=1)
cols=["key","found_in","source","id","doi","arxiv","title","year","venue","type","authors","countries","cited_by","abstract","ta_decision","ta_reason"]
uniq[cols].to_csv("data/screening_titleabstract.csv",index=False)
df[["source","id","doi","title","year","auto_title_rule","out_of_range"]].to_csv("data/records_all_identified.csv",index=False)
summary={"identified_by_source":n_by_source,"identified_total":len(df),
 "removed_by_automation_title_rule_or_year":int(len(auto_excl)),"duplicates_removed":int(n_dups),
 "screened_title_abstract":int(len(uniq)),"ta_reasons":uniq.ta_reason.value_counts().to_dict()}
json.dump(summary,open("data/prisma_counts_stage1.json","w"),indent=2); print(json.dumps(summary,indent=1))
