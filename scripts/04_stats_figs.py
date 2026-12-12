import pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, json, os
os.makedirs("figures",exist_ok=True)
e=pd.read_csv("data/extraction_sheet.csv"); N=len(e); out={"N":N}
def multi(col):
    s=e[col].str.split(";").explode(); s=s[s!="unspecified"]; return s.value_counts()
for col in ["use_cases","deployment","method","risks","languages"]: out[col]=multi(col).to_dict(); out[col+"_unspec"]=int((e[col]=="unspecified").sum())
out["year"]=e.year.value_counts().sort_index().astype(int).to_dict(); out["region"]=e.region.value_counts().to_dict()
out["appraisal"]=e.appraisal_band.value_counts().to_dict(); out["pub_type"]=e.pub_type.value_counts().to_dict()
out["mean_score"]=round(e.appraisal_score.mean(),2)
for q in ["Q1_aim","Q2_design","Q3_sample","Q4_results","Q5_limits"]: out[q]=int(e[q].sum())
out["gcc_titles"]=e[e.region=="GCC"][["study_id","title","year"]].values.tolist()
out["arabic"]=e[e.languages.str.contains("Arabic")][["study_id","title"]].values.tolist()
json.dump(out,open("data/descriptive_stats.json","w"),indent=1,default=str)
def bar(series,fn,xl,h=False):
    plt.figure(figsize=(6,3.4)); 
    (series.sort_values().plot.barh(color="#1f4e79") if h else series.plot.bar(color="#1f4e79"))
    plt.xlabel(xl if h else ""); plt.ylabel("" if h else "Number of studies"); plt.tight_layout(); plt.savefig("figures/"+fn); plt.close()
bar(e.year.value_counts().sort_index(),"fig_year.pdf","Year")
bar(e.region.value_counts(),"fig_region.pdf","Number of studies",h=True)
lab=lambda s:s.rename(index=lambda x:x.replace("_"," "))
bar(lab(multi("use_cases")),"fig_usecase.pdf","Number of studies (multi-coded)",h=True)
bar(lab(multi("method")),"fig_method.pdf","Number of studies (multi-coded)",h=True)
bar(lab(multi("deployment")),"fig_deploy.pdf","Number of studies (multi-coded)",h=True)
bar(lab(multi("risks")),"fig_risk.pdf","Number of studies (multi-coded)",h=True)
print(json.dumps({k:v for k,v in out.items() if k not in("gcc_titles","arabic")},indent=0,default=str)); print(out["gcc_titles"]); print(out["arabic"])
