#!/usr/bin/env python3
"""Check all exporters and static links without deploying or fetching anything."""
import argparse,csv,json,re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse,unquote
from xml.etree import ElementTree as ET
p=Path(__file__).resolve().parents[1]
a=argparse.ArgumentParser();a.add_argument('--release',action='store_true');a.add_argument('--output',type=Path,default=p/'docs');s=a.parse_args();d=s.output
source=json.loads((p/'data/catalogue.json').read_text())
m={e['id']:e for e in source['entries']}
with (d/'exports/bibliography.csv').open() as f: r=list(csv.DictReader(f))
cs=json.loads((d/'exports/bibliography.csl.json').read_text())
bib=(d/'exports/bibliography.bib').read_text()
graph=json.loads((d/'exports/schema.jsonld').read_text())['@graph']
assert set(m)=={x['id'] for x in r}=={x['id'] for x in cs}==set(re.findall(r'^@\w+\{([^,]+),',bib,re.M))
assert len(r)==len(cs)==len(graph)-1==len(m)
for c in cs:
 e=m[c['id']]
 assert c.get('DOI')==e.get('doi')
 assert c.get('ISBN')==(e['isbn'] if e.get('isbn_role')=='self' else None)
 value=c.get('issued',{}).get('date-parts',[])
 if e['issued']:assert value==[[int(n) for n in e['issued'].split('-')]]
for e in r:
 assert e['issued']==(m[e['id']]['issued'] or '')
 record=m[e['id']]
 if record.get('contributor_only'):
  assert not e['author'] and not e['author_orcid']
  assert e['contributor']==source['profile']['name'] and e['contributor_orcid']==source['profile']['orcid']
 else:
  assert e['author']==' | '.join([source['profile']['name'],*record.get('coauthor_groups',[])])
  assert e['author_orcid']==source['profile']['orcid']
 assert e['orcid_put_code']==record.get('orcid_put_code','')
 if e['archived']:
  assert e['source_reported_issued']==e['historical_coverage'] and e['registry_publication_year']
by_id = {c['id']: c for c in cs}
for record in m.values():
 if record.get('archived'):
  note = by_id[record['id']]['note']
  for key in ('historical_coverage','registry_publication_year','archived','doi_registered'):
   assert str(record[key]) in note
for record_id in ('orcid-a03', 'amorino-print'):
 assert by_id[record_id]['publisher'] == source['profile']['name']
assert 'publisher' not in by_id['work-030']
assert by_id['work-032']['number-of-pages'] == '439'
assert m['work-014']['issued']=='2011-10-10' and not m['work-014'].get('doi')
assert m['zen-21277861']['historical_coverage']=='2011-10-10' and m['zen-21277861']['issued']=='2026-07-09'
assert m['orcid-a01']['translation_of']=='orcid-a03'
assert m['orcid-a03']['url']=='https://theresearchpapers.org/haptic_mournings.html'
assert 'san-serriffe.com/product/' in m['work-032']['url']
class Parsed(HTMLParser):
 def __init__(self):super().__init__();self.urls=[];self.robots=[];self.canon=[];self.data=[];self.inld=False
 def handle_starttag(self,t,a):
  a=dict(a)
  if t in ['a','link'] and 'href' in a:self.urls.append(a['href'])
  if t=='meta' and a.get('name')=='robots': self.robots.append(a.get('content'))
  if t=='link' and a.get('rel')=='canonical':self.canon.append(a['href'])
  if t=='script' and a.get('type')=='application/ld+json':self.inld=True
 def handle_data(self,t):
  if self.inld:self.data.append(t)
 def handle_endtag(self,t):
  if t=='script':self.inld=False
pages=sorted(d.rglob('*.html'));assert len(pages)==len(m)+2
all_canon=[]
for page in pages:
 q=Parsed();q.feed(page.read_text());node=json.loads(''.join(q.data));assert node['@context']=='https://schema.org'
 assert q.robots==(['index, follow'] if s.release else ['noindex, nofollow'])
 assert len(q.canon)==int(s.release);all_canon+=q.canon
 for l in q.urls:
  u=urlparse(l)
  if not u.scheme and u.path:assert (page.parent/unquote(u.path)).exists(),(page,l)
tree=ET.parse(d/('sitemap.xml' if s.release else 'sitemap.preview.xml'))
assert len(tree.getroot())==len(pages)
if s.release:assert set(all_canon)=={el.text for el in tree.getroot().findall('./{*}url/{*}loc')}
for bad in ['https://drive.google.com','https://docs.google.com','flavia@','tamcheeky@','file:///Users/','example.invalid','BEGIN PRIVATE KEY']:
 assert bad not in (p/'data/catalogue.json').read_text(),bad
assert not list(d.rglob('*.pdf')), 'No publications should be bundled'
print(f'{len(m)} matching exports, {len(pages)} static pages, working relative links, date and rights sentinels, sitemap and robots checked.')
