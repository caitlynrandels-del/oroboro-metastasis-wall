import urllib.request, urllib.parse, json, time, sys
B="https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
Q={
 "curcumin":"curcumin metastasis review[pt] AND pubmed pmc[sb]",
 "berberine":"berberine metastasis review[pt] AND pubmed pmc[sb]",
 "artemisinin":"(artesunate OR artemisinin OR dihydroartemisinin) metastasis review[pt] AND pubmed pmc[sb]",
 "ginsenoside_Rg3":"ginsenoside Rg3 metastasis AND pubmed pmc[sb]",
 "EGCG":"epigallocatechin gallate metastasis review[pt] AND pubmed pmc[sb]",
 "resveratrol":"resveratrol metastasis review[pt] AND pubmed pmc[sb]",
 "baicalin":"(baicalin OR baicalein) metastasis review[pt] AND pubmed pmc[sb]",
 "triptolide":"triptolide metastasis AND pubmed pmc[sb]",
 "astragalus_polysaccharide":"astragalus polysaccharide tumor immune review[pt] AND pubmed pmc[sb]",
 "mistletoe":"Viscum album cancer immune review[pt] AND pubmed pmc[sb]",
 "Fe":"iron and cancer review[pt] Torti AND pubmed pmc[sb]",
 "Cu":"copper cancer angiogenesis review[pt] AND pubmed pmc[sb]",
 "Zn":"zinc immune function review[pt] AND pubmed pmc[sb]",
 "Se":"selenium selenoproteins immunity review[pt] AND pubmed pmc[sb]",
 "Mg":"magnesium LFA-1 CD8 T cell",
 "Ca":"Orai1 STIM1 breast tumor cell migration metastasis",
 "Mn":"manganese cGAS-STING antitumor immune",
}
out={}
for k,q in Q.items():
    u=B+"esearch.fcgi?"+urllib.parse.urlencode(dict(db="pubmed",term=q,retmax=6,sort="relevance",retmode="json"))
    ids=json.load(urllib.request.urlopen(u))["esearchresult"]["idlist"]; time.sleep(0.4)
    if not ids: out[k]=[]; continue
    s=json.load(urllib.request.urlopen(B+"esummary.fcgi?"+urllib.parse.urlencode(dict(db="pubmed",id=",".join(ids),retmode="json"))))["result"]; time.sleep(0.4)
    out[k]=[]
    for i in ids:
        r=s[i]; pmc=[a["value"] for a in r.get("articleids",[]) if a["idtype"]=="pmc"]
        out[k].append(dict(pmid=i,pmc=pmc[0] if pmc else "",title=r["title"],journal=r["source"],year=r["pubdate"][:4],authors=(r["authors"][0]["name"] if r["authors"] else "")))
    print(k); [print("  ",x["pmid"],x["pmc"],x["year"],x["authors"],"|",x["title"][:120],"|",x["journal"]) for x in out[k]]
json.dump(out,open("pubmed_search_raw.json","w"),indent=1)
