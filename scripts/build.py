#!/usr/bin/env python3
"""Regenerate citations, static views and discovery metadata from data/catalogue.json."""
from pathlib import Path
from urllib.parse import urlparse
import argparse, csv, html, io, json, os, re, shutil, uuid
from datetime import date

root=Path(__file__).resolve().parents[1]
arg=argparse.ArgumentParser()
arg.add_argument('--release',action='store_true',help='Generate an indexable build after approval; does not publish anything.')
arg.add_argument('--base-url',help='Confirmed final site URL with path and trailing slash; required for --release.')
arg.add_argument('--output',type=Path,default=root/'docs')
opts=arg.parse_args()
out=opts.output.resolve()
if out in [root, root/'data', root/'scripts'] or out.parent==out: raise SystemExit('Choose a dedicated generated output directory.')
base=(opts.base_url or 'http://localhost:8000/').rstrip('/')+'/'
u=urlparse(base)
if opts.release and (u.scheme!='https' or not u.hostname or u.hostname in ('localhost','example.com','example.org','127.0.0.1') or u.hostname.endswith('.invalid') or u.query or u.fragment or u.username or u.password):
 raise SystemExit('Release requires an explicit confirmed HTTPS publication URL.')
if opts.release and not opts.base_url:raise SystemExit('Release URL not supplied.')
data=json.loads((root/'data/catalogue.json').read_text())
p=data['profile']; groups=data['constellations']; entries=data['entries']
labels={'web-essay':'Web essay','newspaper-article':'Newspaper article','magazine-article':'Magazine article','chapter':'Chapter / catalogue contribution','lecture':'Public lecture','artwork':'Artwork / public presentation','book':'Book','micropublication':'Printed micropublication','newsletter':'Newsletter dispatch','archive-edition':'Preservation edition','archive-collection':'Archival collection'}
csltypes={'web-essay':'post-weblog','newspaper-article':'article-newspaper','magazine-article':'article-magazine','chapter':'chapter','lecture':'speech','artwork':'graphic','book':'book','micropublication':'pamphlet','newsletter':'post-weblog','archive-edition':'document','archive-collection':'collection'}
btypes={'chapter':'incollection','newspaper-article':'article','magazine-article':'article','book':'book','micropublication':'booklet'}
stypes={'web-essay':'BlogPosting','newspaper-article':'NewsArticle','magazine-article':'Article','chapter':'Chapter','lecture':'CreativeWork','artwork':'VisualArtwork','book':'Book','micropublication':'CreativeWork','newsletter':'BlogPosting','archive-edition':'CreativeWork','archive-collection':'Collection'}
labels['video'] = 'Video contribution'
csltypes['video'] = 'motion_picture'
stypes['video'] = 'VideoObject'
labels.update({'discussion':'Public discussion', 'interview':'Interview / podcast', 'sound':'Sound work'})
csltypes.update({'discussion':'speech', 'interview':'interview', 'sound':'broadcast'})
stypes.update({'discussion':'CreativeWork', 'interview':'CreativeWork', 'sound':'AudioObject'})
pid=p['about']+'#flavia-dzodan'
uid=lambda i:'urn:uuid:'+str(uuid.uuid5(uuid.NAMESPACE_URL,pid+'/'+i))
estab={e['id']:e for e in entries}
assert len(estab)==len(entries), 'Duplicate IDs'
seen=set()
for e in entries:
 assert re.fullmatch('[a-z0-9][a-z0-9-]+',e['id']) and e['title'] and e['kind'] in labels
 assert e.get('constellations') and set(e['constellations'])<=groups.keys()
 d=e['issued']
 if d:
  assert re.fullmatch(r'\d{4}(?:-\d\d(?:-\d\d)?)?',d)
  date.fromisoformat(d+('-01-01' if len(d)==4 else '-01' if len(d)==7 else ''))
 else:assert e['date_basis']=='undated'
 for k in ('url','witness','corroborating_url'):
  if e.get(k):
   w=urlparse(e[k]);assert w.scheme in ('http','https') and w.hostname and not w.username and w.hostname not in ['drive.google.com','docs.google.com','chatgpt.com'],e['id']
 assert e.get('url') or e.get('witness') or e.get('archives'),e['id']
 if e.get('doi'):
  assert e['doi'] not in seen and re.fullmatch(r'10\.\d{4,9}/\S+',e['doi']);seen.add(e['doi'])
 if e['date_basis']=='repository publication':assert e['issued']==e['archived'] and e.get('historical_coverage')
 for ref in e.get('related',[])+([e['translation_of']] if 'translation_of' in e else []):assert ref in estab
for e in entries:
 assert all(d in seen for d in e.get('archives',[]))
entries=sorted(entries,key=lambda e:(e['issued'] or '9999',e['id']))
links=lambda e: [(lab,e[key]) for lab,key in [('Publication or authorized listing','url'),('Source witness','witness'),('Corroborating source','corroborating_url')] if e.get(key)]+[('Preservation record (separate edition or collection)','https://doi.org/'+d) for d in e.get('archives',[])]
def orcid_work_url(e):
 return 'https://pub.orcid.org/v3.0/'+p['orcid'].rstrip('/').split('/')[-1]+'/work/'+e['orcid_put_code']

def credited_names(e):
 return [p['name'], *e.get('coauthor_groups', [])]

def archive_dates(e):
 return (f"Source-reported issue date or range: {e['historical_coverage']}. "
         f"DataCite publication year: {e['registry_publication_year']}. "
         f"Zenodo deposit date: {e['archived']}. DOI registration date: {e['doi_registered']}.")

def citation_note(e):
 parts = []
 if e.get('role'):
  parts.append(p['name']+' ('+e['role']+').')
 parts.append(e.get('note', ''))
 if e.get('archived'):
  parts.append(archive_dates(e))
 elif e['date_basis'] not in ('publication', 'undated'):
  parts.append('Date refers to '+e['date_basis']+'.')
 if e.get('archives'):
  parts.append('Zenodo preservation DOI (separate edition or collection): '+', '.join(e['archives'])+'.')
 if e.get('start_page'):
  parts.append('Chapter begins on p. '+e['start_page']+'.')
 return ' '.join(filter(None,parts))

def person():
 return {'@type':'Person','@id':pid,'name':p['name'],'givenName':p['given'],'familyName':p['family'],'url':p['about'],'sameAs':[p['orcid']],'description':p['description'],'identifier':{'@type':'PropertyValue','propertyID':'ORCID','value':p['orcid'].split('/')[-1],'url':p['orcid']}}
def work(e):
 a={'@type':stypes[e['kind']],'@id':uid(e['id']),'name':e['title']}
 credit = 'contributor' if e.get('contributor_only') else 'author'
 a[credit]={'@id':pid}
 if e.get('coauthor_groups'):
  a[credit]=[a[credit]]+[{'@type':'Organization','name':n} for n in e['coauthor_groups']]
 if e.get('language'):a['inLanguage']=e['language']
 a['keywords']=[groups[g] for g in e['constellations']]
 if e.get('role'):a['description']=citation_note(e)
 if e.get('orcid_put_code'):a['sameAs']=orcid_work_url(e)
 if e['issued'] and e['date_basis']=='publication':a['datePublished']=e['issued']
 if e.get('archived'):
  a['dateCreated']=e['archived']
  a['description']=archive_dates(e)
 if e.get('historical_coverage'):a['temporalCoverage']=e['historical_coverage']
 if e.get('publisher'):
  a['publisher'] = {'@id':pid} if e['publisher']==p['name'] else {'@type':'Organization','name':e['publisher']}
 if e.get('funder')==p['name']:a['funder']={'@id':pid}
 if e.get('page_count'):a['numberOfPages']=e['page_count']

 if e.get('venue') and e['kind'] in ('chapter','web-essay','newsletter','magazine-article','newspaper-article'):
  a['isPartOf']={'@type':'Book' if e['kind']=='chapter' else 'CreativeWork','name':e['venue']}
  if e.get('isbn_role')=='container':a['isPartOf']['isbn']=e['isbn']
 if e.get('isbn_role')=='self':a['isbn']=e['isbn']
 if e.get('doi'):a['identifier']={'@type':'PropertyValue','propertyID':'DOI','value':e['doi']}
 if e.get('archives'):a['subjectOf']=[{'@type':'CreativeWork','url':'https://doi.org/'+d} for d in e['archives']]
 if e.get('url'):a['url']=e['url']
 if e.get('translation_of'):a['translationOfWork']={'@id':uid(e['translation_of'])}
 return a
def csl_name(name):
 g,sep,f=name.strip().rpartition(' ')
 return {'given':g,'family':f} if sep else {'literal':name}
def csl(e):
 a={'id':e['id'],'type':csltypes[e['kind']],'title':e['title']}
 names=[{'given':p['given'],'family':p['family']}] + [{'literal':n} for n in e.get('coauthor_groups',[])]
 a['contributor' if e.get('contributor_only') else 'author']=names
 if e.get('language'):a['language']=e['language']
 if e['issued']:a['issued']={'date-parts':[[int(n) for n in e['issued'].split('-')]]}
 for x,y in [('venue','container-title'),('url','URL'),('doi','DOI'),('pages','page'),('isbn','ISBN'),('issn','ISSN'),('publisher','publisher')]:
  if e.get(x) and not (x=='isbn' and e.get('isbn_role')=='container'):a[y]=e[x]
 if e.get('page_count'):a['number-of-pages']=str(e['page_count'])
 if 'editors' in e:a['editor']=[csl_name(n) for n in e['editors']]
 note=citation_note(e)
 if e.get('isbn_role')=='container':note=(note+' Container ISBN: '+e['isbn']+'.').strip()
 if not e.get('url') and e.get('witness'):a['URL']=e['witness']
 if note:a['note']=note
 return a
def tex(s):
 conv={'\\':r'\textbackslash{}','&':r'\&','%':r'\%','$':r'\$','#':r'\#','_':r'\_','{':r'\{','}':r'\}','~':r'\textasciitilde{}','^':r'\textasciicircum{}'}
 return ''.join(conv.get(c,c) for c in s)
def bib(e):
 a=csl(e)
 pairs=[('title','{'+tex(e['title'])+'}')]
 if e.get('contributor_only'):
  pairs.append(('contributor','Dzodan, Flavia'))
 else:
  names=['Dzodan, Flavia']+['{'+tex(n)+'}' for n in e.get('coauthor_groups',[])]
  pairs.append(('author',' and '.join(names)))
 if e['issued']:
  pairs.append(('year',e['issued'][:4]));pairs.append(('date',e['issued']))
 if e.get('venue') and e['kind'] not in ('book','micropublication','archive-edition','archive-collection'):pairs.append(({'chapter':'booktitle','newspaper-article':'journal','magazine-article':'journal'}.get(e['kind'],'howpublished'),tex(e['venue'])))
 for k in ('publisher','isbn','issn','page','doi','url','note'):
  v=a.get({'doi':'DOI','url':'URL','isbn':'ISBN','issn':'ISSN'}.get(k,k))
  if v:pairs.append(('pages' if k=='page' else k,v if k in ('doi','url') else tex(v.replace('–','--') if k=='page' else v)))
 if e.get('page_count'):pairs.append(('pagetotal',str(e['page_count'])))
 if e.get('editors'):pairs.append(('editor',tex(' and '.join(e['editors']))))
 return '@'+btypes.get(e['kind'],'misc')+'{'+e['id']+',\n'+',\n'.join('  '+k+' = {'+v+'}' for k,v in pairs)+'\n}'
def dump(o):return json.dumps(o,indent=2,ensure_ascii=False)+'\n'
def write(name,s):
 f=out/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(s,encoding='utf-8')
def h(s):return html.escape(str(s),quote=True)
def A(label,url):return '<a href="'+h(url)+'">'+h(label)+'</a>'
paths=['','constellations/']+['works/'+e['id']+'/' for e in entries]
if out.exists() and not (out/'.bibliography-generated').exists():raise SystemExit('Refusing to overwrite an unmarked output directory.')
if out.exists():shutil.rmtree(out)
write('.bibliography-generated','Generated by scripts/build.py\n')
def htmlfile(path,title,main,meta,pre):
 ld=json.dumps(meta,ensure_ascii=False).replace('<','\\u003c')
 canonical=f'<link rel="canonical" href="{h(base+path)}">' if opts.release else ''
 badge='' if opts.release else '<div class="flag">Private review build · not for indexing</div>'
 nav=' · '.join(A(label,pre+loc) for label,loc in [('Chronology','index.html'),('Constellations','constellations/index.html'),('BibTeX','exports/bibliography.bib'),('CSL-JSON','exports/bibliography.csl.json'),('CSV','exports/bibliography.csv')])
 text=f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{h(title)} | Flavia Dzodan</title>
<meta name="description" content="Bibliographic metadata for the independent research practice of Flavia Dzodan.">
<meta name="robots" content="{'index, follow' if opts.release else 'noindex, nofollow'}">{canonical}
<link rel="stylesheet" href="{pre}style.css"><script type="application/ld+json">{ld}</script></head>
<body>{badge}<header><a class="brand" href="{pre}index.html">FLAVIA DZODAN / RESEARCH BIBLIOGRAPHY</a><nav aria-label="Bibliography">{nav}</nav></header><main>{main}</main>
<footer>Bibliographic metadata only. Copyright and access terms remain with each linked source. {A('ORCID',p['orcid'])} · {A('The Research Papers',p['about'])}</footer></body></html>'''
 write(path+'index.html',text)
def info(e):
 if not e['issued']:return 'Undated'
 return e['issued']+({'author-archive witness':' (dated archive witness)','public presentation':' (public presentation)','repository publication':' (preserved)'}.get(e['date_basis'],''))
def card(e,pre=''):
 return '<li class="entry"><span class="date">'+h(info(e))+'</span><div>'+A(e['title'],pre+'works/'+e['id']+'/index.html')+'<small>'+h(' · '.join(y for y in [labels[e['kind']],e.get('venue')] if y))+'</small></div></li>'
def list_(seq,pre=''):return '<ul class="entries">'+''.join(card(e,pre) for e in seq)+'</ul>'
def block(seq,pre=''):
 result=''; last=None
 for e in seq:
  year=e['issued'][:4] if e['issued'] else 'Undated'
  if year!=last:
   if last is not None:result+='</ul></section>'
   result+='<section><h2>'+year+'</h2><ul class="entries">';last=year
  result+=card(e,pre)
 return result+('</ul></section>' if last else '')
def graph(*objs):return {'@context':'https://schema.org','@graph':list(objs)}
archives=[e for e in entries if e['kind'].startswith('archive-')]
main='<h1>Research bibliography</h1><p class="lead">'+h(p['description'])+'</p><p>'+ ' · '.join(A(k,p[v]) for k,v in [('Research profile','about'),('ORCID','orcid'),('Zenodo','zenodo'),('Dispatches','newsletter'),('Transversal Media','imprint')])+'</p><p>Original publications and public presentations are listed by their documented dates. Later preservation records are shown separately below.</p><details open><summary>Original publications and presentations</summary>'+block([e for e in entries if e not in archives])+'</details><details><summary>Preservation editions and collections</summary>'+block(archives)+'</details>'
htmlfile('','Chronology',main,graph(person(),{'@type':'CollectionPage','name':'Research bibliography','about':{'@id':pid}}),'')
main='<h1>Research constellations</h1><p>These are reading paths, not exclusive subject categories. Entries can appear in more than one group.</p>'
for gid,g in groups.items():main+=f'<section id="{gid}"><h2>{h(g)}</h2>'+list_([e for e in entries if gid in e['constellations']],'../')+'</section>'
htmlfile('constellations/','Research constellations',main,graph(person(),{'@type':'CollectionPage','name':'Research constellations','about':{'@id':pid}}),'../')
for e in entries:
 es=[('Record type',labels[e['kind']]),('Date',info(e)),('Flavia Dzodan’s role',e.get('role')),('Venue',e.get('venue')),('Publisher',e.get('publisher')),('Publication financed by',e.get('funder')),('Page count',e.get('page_count')),('Pages',e.get('pages') or (('Starts p. '+e['start_page']) if e.get('start_page') else None)),('Edition ISBN' if e.get('isbn_role')=='self' else 'Container ISBN',e.get('isbn')),('Source-reported issue date or range',e.get('historical_coverage')),('DataCite publication year',e.get('registry_publication_year')),('Zenodo deposit date',e.get('archived')),('DOI registration date',e.get('doi_registered')),('Existing DOI',e.get('doi')),('Concept DOI (same archive family)',e.get('concept_doi')),('Evidence',e['evidence_basis'])]
 lines=''.join('<dt>'+h(k)+'</dt><dd>'+h(v)+'</dd>' for k,v in es if v)
 src=''.join('<li>'+A(label,url)+'</li>' for label,url in links(e))
 if e.get('orcid_put_code'):src+='<li>'+A('Public ORCID work record',orcid_work_url(e))+'</li>'
 rel=' · '.join(A(estab[i]['title'],'../'+i+'/index.html') for i in e.get('related',[])+([e['translation_of']] if e.get('translation_of') else []))
 tags=' · '.join(A(groups[i],'../../constellations/index.html#'+i) for i in e['constellations'])
 main='<h1>'+h(e['title'])+'</h1><p>'+h(' · '.join(credited_names(e)))+'</p><dl>'+lines+'</dl><p>'+h(e.get('note',''))+'</p><ul>'+src+'</ul>'+('<p>Related work: '+rel+'</p>' if rel else '')+'<p>'+tags+'</p>'
 htmlfile('works/'+e['id']+'/',e['title'],main,graph(person(),work(e)),'../../')
write('style.css',(root/'scripts/site.css').read_text())
write('.nojekyll','')
write('exports/bibliography.csl.json',dump([csl(e) for e in entries]))
write('exports/bibliography.bib','% Generated from data/catalogue.json. UTF-8. Full dates use the BibLaTeX date field; year is retained for BibTeX.\n\n'+'\n\n'.join(map(bib,entries))+'\n')
write('exports/schema.jsonld',dump(graph(person(),*[work(e) for e in entries])))
fields=['id','title','author','author_orcid','kind','issued','date_basis','historical_coverage','source_reported_issued','registry_publication_year','archived','doi_registered','venue','publisher','funder','language','page_count','pages','start_page','isbn','isbn_role','issn','doi','concept_doi','url','witness','corroborating_url','archives','constellations','editors','translation_of','related','evidence_basis','note','role','contributor','contributor_orcid','orcid_put_code']
f=io.StringIO(); w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
for e in entries:
 row={k:' | '.join(v) if isinstance(v,list) else v for k,v in e.items() if k in fields}
 if e.get('contributor_only'):
  row.update(contributor=p['name'],contributor_orcid=p['orcid'])
 else:
  row.update(author=' | '.join(credited_names(e)),author_orcid=p['orcid'])
 row['source_reported_issued']=e.get('historical_coverage','')
 w.writerow(row)
write('exports/bibliography.csv',f.getvalue())
if opts.release:
 write('sitemap.xml','<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join('  <url><loc>'+h(base+x)+'</loc></url>\n' for x in paths)+'</urlset>\n')
 if u.path in ('','/'):write('robots.txt','User-agent: *\nAllow: /\nSitemap: '+base+'sitemap.xml\n')
else:
 write('sitemap.preview.xml','<?xml version="1.0" encoding="UTF-8"?>\n<!-- Local test only. Do not submit to search engines. -->\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join('  <url><loc>'+h(base+x)+'</loc></url>\n' for x in paths)+'</urlset>\n')
 write('robots.txt','User-agent: *\nDisallow: /\n')
print(f'{len(entries)} entries; {len(archives)} preservation records; {len(paths)} pages; '+('RELEASE (not deployed)' if opts.release else 'LOCAL REVIEW'))
