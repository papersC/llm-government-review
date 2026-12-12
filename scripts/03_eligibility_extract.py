"""Eligibility (record + abstract), coding/extraction and MMAT-style appraisal."""
import pandas as pd, re, json
s=pd.read_csv("data/screening_titleabstract.csv")
c=s[s.ta_decision=="include_ta"].copy()
EMP=re.compile(r"we (conduct|survey|interview|evaluat|test|deploy|develop|propose|build|implement|analy[sz]|present|introduce|design|examin|investigat|compar|benchmark|report|explore|assess|collect|fine-tun|construct|use)|interview|survey(ed)? of|questionnaire|respondent|participants|experiment|case study|dataset|data set|benchmark|prototype|pilot|deployed|field study|mixed[- ]method|regression|structural equation|PLS-SEM|accuracy|F1|precision|evaluation|evaluated|empirical",re.I)
POS=re.compile(r"(this|the) (position|perspective|commentary|viewpoint|essay|opinion) (paper|piece|article)|we argue|conceptual (paper|framework)|theoretical (paper|essay)",re.I)
def elig(r):
    ab=str(r.abstract)
    if re.search(r": a survey$|^vision paper|research agenda$|^a survey",str(r.title),re.I): return "exclude","F3_secondary_or_agenda_paper_identified_at_eligibility"
    if POS.search(ab) and not EMP.search(ab): return "exclude","F1_conceptual_or_opinion_no_empirical_component"
    if not EMP.search(ab): return "exclude","F2_no_empirical_or_design_evaluation_reported"
    return "include",""
d=c.apply(lambda r: pd.Series(elig(r),index=["el_decision","el_reason"]),axis=1)
c=pd.concat([c,d],axis=1)
c[["key","title","year","doi","el_decision","el_reason"]].to_csv("data/eligibility_decisions.csv",index=False)
cand=c[c.el_decision=="include"].copy()
import glob
man=pd.concat([pd.read_csv(f) for f in sorted(glob.glob("data/manual_review_v*.csv"))])
man=man.drop_duplicates("key")
missing=cand[~cand.key.isin(man.key)]
if len(missing):
    print("UNREVIEWED CANDIDATES:",len(missing)); missing[["key","title","year","abstract"]].to_csv("data/_unreviewed.csv",index=False); raise SystemExit
md=dict(zip(man.key,man.manual_decision)); mr=dict(zip(man.key,man.manual_reason)); mn=dict(zip(man.key,man.manual_note))
cand["manual_decision"]=cand.key.map(md); cand["manual_reason"]=cand.key.map(mr); cand["manual_note"]=cand.key.map(mn)
cand[cand.manual_decision=="exclude"][["key","title","year","doi","manual_reason","manual_note"]].to_csv("data/manual_review_exclusions.csv",index=False)
inc=cand[cand.manual_decision=="include"].copy()
sc=pd.read_csv("data/screening_titleabstract.csv")
sc["eligibility_decision"]=sc.key.map(dict(zip(c.key,c.el_decision))); sc["eligibility_reason"]=sc.key.map(dict(zip(c.key,c.el_reason)))
sc["manual_review_decision"]=sc.key.map(md); sc["manual_review_reason"]=sc.key.map(mr)
sc["final_status"]=sc.apply(lambda r:"included" if r.manual_review_decision=="include" else ("excluded: "+str(r.manual_review_reason) if r.manual_review_decision=="exclude" else ("excluded: "+str(r.eligibility_reason) if r.eligibility_decision=="exclude" else ("excluded: "+str(r.ta_reason) if r.ta_decision=="exclude" else "?"))),axis=1)
sc.to_csv("data/screening_titleabstract.csv",index=False)
def codes(txt,dic):
    return ";".join(k for k,p in dic.items() if re.search(p,txt,re.I)) or "unspecified"
USE={"citizen_services_chatbots":r"chatbot|citizen|conversational|virtual assistant|question[- ]answer|enquir|inquir|help ?desk|customer service",
 "policy_analysis_drafting":r"policy (draft|analys|making|maker|formulat|brief)|policymak|consultation|public comment|deliberat",
 "document_processing":r"document|summari[sz]|classif|extract|form[s ]|records|archiv|translation|information retrieval",
 "legal_regulatory":r"legal|law\b|laws\b|regulat(ory|ion) (text|compliance|document)|court|judicial|legislat|compliance",
 "internal_productivity":r"productiv|civil servant|public servant|employee|workforce|staff|workplace|work tasks|efficiency",
 "procurement_finance_tax":r"procurement|tender|tax|budget|audit|fraud",
 "public_safety_emergency":r"emergency|disaster|police|crime|public safety|crisis",
 "urban_transport_infra":r"urban|smart city|transport|traffic|planning",
 "health_social_services":r"public health|social (service|welfare|benefit|care)|welfare",
 "open_data_statistics":r"open (government )?data|statistic|census|text-to-sql|sql"}
DEP={"RAG":r"retrieval[- ]augmented|\bRAG\b|retrieval augmented|vector (database|store)|knowledge base",
 "fine_tuning":r"fine[- ]tun|LoRA|instruction[- ]tun|domain[- ]adapt",
 "prompting_only":r"prompt engineering|zero[- ]shot|few[- ]shot|prompting|chain[- ]of[- ]thought",
 "agents_tools":r"\bagent|agentic|tool use|multi-agent",
 "open_weight_onprem":r"open[- ]source (llm|model)|llama|mistral|falcon|jais|qwen|on[- ]prem|local(ly)? deploy|self-host|sovereign",
 "commercial_api_cloud":r"gpt-?3|gpt-?4|chatgpt|openai|gemini|claude|copilot|azure|api"}
METH={"survey_quant":r"survey|questionnaire|respondent|structural equation|PLS-SEM|regression|TAM|UTAUT",
 "qualitative_interview":r"interview|focus group|qualitative|thematic analysis|ethnograph",
 "case_study":r"case study|case of|deployment in|pilot",
 "experiment_benchmark":r"experiment|benchmark|accuracy|F1|precision|recall|evaluat(ed|ion) (on|of|using)|dataset|test set|RCT|randomi[sz]ed",
 "design_science_system":r"we (propose|develop|build|design|implement|present|introduce)|framework|system|prototype|architecture|pipeline",
 "document_policy_analysis":r"content analysis|document analysis|policy documents|guidelines (analysis|review)"}
RISK={"hallucination_accuracy":r"hallucinat|inaccura|factual|misinformation|reliab|error",
 "bias_fairness":r"\bbias|fairness|discriminat|equit",
 "privacy_security":r"privacy|data protection|confidential|security|personal data|GDPR",
 "accountability_transparency":r"accountab|transparen|explainab|audit|responsib",
 "procurement_vendor":r"procure|vendor|lock-in|contract|cost",
 "trust_legitimacy":r"\btrust|legitima|acceptance",
 "skills_workforce":r"skill|training|literacy|workforce|job",
 "human_oversight":r"human[- ](in|on)[- ]the[- ]loop|human oversight|human review|human supervision"}
LANG={"Arabic":r"arabic","Chinese":r"chinese|mandarin","Spanish/Portuguese":r"spanish|portuguese|brazil","German":r"german","Korean":r"korean","Japanese":r"japanese","Indic":r"hindi|bengali|indian language|tamil|telugu","Indonesian/Malay":r"indonesia|malay","Low-resource/other":r"low[- ]resource|swahili|african language|multilingual"}
GCC=r"united arab emirates|\bUAE\b|\bdubai|abu dhabi|\bsaudi|\bqatar|\boman\b|omani|\bkuwait|\bbahrain|gulf cooperation|\bGCC\b|emirat"
REG={"AE":"GCC","SA":"GCC","QA":"GCC","OM":"GCC","KW":"GCC","BH":"GCC"}
EU=set("AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE GB NO CH IS".split())
ASIA=set("CN JP KR IN SG MY ID TH VN PH TW HK PK BD LK NP KZ".split())
NA={"US","CA"}; LAT=set("BR MX AR CL CO PE EC UY".split()); MENA=set("EG JO LB MA TN DZ IQ IR TR PS IL".split())
AFR=set("NG KE ZA GH ET TZ UG RW".split()); OCE={"AU","NZ"}
def region(r):
    cs=[x for x in str(r.countries).split(";") if x and x!="nan"]
    txt=str(r.title)+" "+str(r.abstract)
    if re.search(GCC,txt,re.I): return "GCC"
    regs=set()
    for x in []:
        regs.add("Europe" if x in EU else "Asia-Pacific" if x in ASIA|OCE else "North America" if x in NA else "Latin America" if x in LAT else "MENA (non-GCC)" if x in MENA else "Africa" if x in AFR else "Other")
    if True:
        t=txt
        B=lambda p: re.search(r"\b("+p+r")\b",t,re.I)
        if B("china|chinese|india|indian|korea|korean|japan|japanese|singapore|indonesia|indonesian|malaysia|malaysian|vietnam|vietnamese|taiwan|taiwanese|australia|australian|new zealand|thailand|thai|philippines|pakistan|bangladesh|kazakhstan|hong kong|tamil nadu"): regs.add("Asia-Pacific")
        if B("europe|european|EU|germany|german|france|french|italy|italian|spain|spanish government|netherlands|dutch|sweden|swedish|finland|finnish|norway|norwegian|denmark|danish|estonia|estonian|UK|united kingdom|britain|british|poland|polish|portugal|portuguese government|croatia|croatian|swiss|switzerland|austria|belgium|greece|greek|ireland|irish|czech|slovenia|romania|hungary"): regs.add("Europe")
        if re.search(r"\bunited states\b|\bU\.S\.|\bUSA\b|\bUS (federal|government|state|agenc|public)|\bcanada\b|\bcanadian\b|\bamerican\b",t,re.I): regs.add("North America")
        if B("brazil|brazilian|mexico|mexican|chile|chilean|colombia|colombian|latin america|peru|peruvian|argentina|ecuador|uruguay"): regs.add("Latin America")
        if B("africa|african|nigeria|nigerian|kenya|kenyan|ghana|ghanaian|ethiopia|rwanda|tanzania|uganda"): regs.add("Africa")
        if B("egypt|egyptian|jordan|jordanian|morocco|moroccan|turkey|turkish|iran|iranian|iraq|lebanon|tunisia|algeria"): regs.add("MENA (non-GCC)")
    if not regs:
        if any(x in REG for x in cs): return "GCC"
        for x in cs:
            regs.add("Europe" if x in EU else "Asia-Pacific" if x in ASIA|OCE else "North America" if x in NA else "Latin America" if x in LAT else "MENA (non-GCC)" if x in MENA else "Africa" if x in AFR else "Other")
    if not regs: return "Not determinable"
    return "Multi-region" if len(regs)>1 else regs.pop()
def mmat(r):
    ab=str(r.abstract)
    q1=bool(re.search(r"aim|objective|research question|purpose|we (investigate|examine|explore|ask|study)|this (study|paper|article)",ab,re.I))
    q2=bool(re.search(r"interview|survey|experiment|case study|dataset|benchmark|mixed[- ]method|qualitative|quantitative|design science|thematic|regression",ab,re.I))
    q3=bool(re.search(r"\b\d{2,}\b ?(participants|respondents|interviews|civil servants|public servants|documents|questions|queries|agencies|municipalities|cases|samples|records|employees|officials)|\bn ?= ?\d+",ab,re.I))
    q4=bool(re.search(r"\d+(\.\d+)? ?%|accuracy|F1|significant|p ?<|outperform|improv|reduc|increase|found that|results (show|indicate|reveal|suggest)|findings (show|indicate|reveal|suggest)",ab,re.I))
    q5=bool(re.search(r"limitation|challenge|risk|caveat|future (work|research)",ab,re.I))
    sc=sum([q1,q2,q3,q4,q5])
    return pd.Series([int(q1),int(q2),int(q3),int(q4),int(q5),sc,"high" if sc>=4 else "moderate" if sc==3 else "low"],index=["Q1_aim","Q2_design","Q3_sample","Q4_results","Q5_limits","appraisal_score","appraisal_band"])
inc["text"]=inc.title.astype(str)+" "+inc.abstract.astype(str)
inc["use_cases"]=inc.text.apply(lambda t:codes(t,USE))
inc["deployment"]=inc.text.apply(lambda t:codes(t,DEP))
inc["method"]=inc.text.apply(lambda t:codes(t,METH))
inc["risks"]=inc.text.apply(lambda t:codes(t,RISK))
inc["languages"]=inc.text.apply(lambda t:codes(t,LANG))
inc["region"]=inc.apply(region,axis=1)
inc["pub_type"]=inc.apply(lambda r:"preprint" if ("arxiv" in str(r.venue).lower() or str(r.found_in)=="arXiv") else "peer-reviewed/other",axis=1)
inc=pd.concat([inc,inc.apply(mmat,axis=1)],axis=1)
inc=inc.sort_values(["year","title"]).reset_index(drop=True)
inc.insert(0,"study_id",[f"S{i+1:03d}" for i in range(len(inc))])
inc.drop(columns=["text"]).to_csv("data/extraction_sheet.csv",index=False)
cnt={"assessed_for_eligibility":len(c),"eligibility_excluded":c.el_reason.value_counts().drop("",errors="ignore").to_dict(),"candidates_after_rules":len(cand),"manual_excluded":cand[cand.manual_decision=="exclude"].manual_reason.value_counts().to_dict(),"manual_excluded_n":int((cand.manual_decision=="exclude").sum()),"included":len(inc)}
json.dump(cnt,open("data/prisma_counts_stage2.json","w"),indent=2);print(cnt)
print(inc.year.value_counts().sort_index().to_dict()); print(inc.region.value_counts().to_dict()); print(inc.pub_type.value_counts().to_dict())
