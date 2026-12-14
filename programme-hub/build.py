#!/usr/bin/env python3
"""Opt-in public programme reading edition. Does not change the existing docgen contract."""
import argparse, hashlib, html, json, os, pathlib, re, shutil, subprocess, tempfile, zipfile
P=pathlib.Path
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def run(*cmd): subprocess.run(cmd,check=True)
def esc(s): return html.escape(str(s),quote=True)
def build(project, output, commit, pipeline_commit, overlay=False, language="en"):
    src=project/'publication/rc1' if language=="en" else project/'publication/rc1/da'
    cfg=json.loads((src/'publication.json').read_text())
    allow=['book.md','executive-summary.md','slides.json','presentation.pptx','presentation.pdf']
    has_pilot=language=='da' and cfg['source_files']==allow+['pilot.md']
    if has_pilot: allow.append('pilot.md')
    if cfg['source_files']!=allow: raise ValueError('Unexpected public source allowlist')
    pilot_url=cfg.get('pilot_url','')
    if pilot_url and pilot_url!='https://froekjaer.github.io/collaborative-intelligence/da/pilot/': raise ValueError('Unexpected pilot URL')
    for name in ['publication.json',*allow]:
        p=src/name
        if not p.is_file() or p.is_symlink(): raise ValueError(f'Missing or unsafe source: {name}')
        if p.suffix in ('.md','.json') and re.search(r'collaborative-intelligence-research|@froekjaer\.dk|CI_V2_R1_Review_',p.read_text(),re.I): raise ValueError('Private locator in public input')
    with zipfile.ZipFile(src/'presentation.pptx') as z:
        if z.testzip() or 'ppt/presentation.xml' not in z.namelist(): raise ValueError('Invalid PPTX')
    if not (src/'presentation.pdf').read_bytes().startswith(b'%PDF'): raise ValueError('Missing presentation PDF')
    if not re.fullmatch('#[0-9A-Fa-f]{6}',cfg['color']): raise ValueError('Invalid colour')
    output.mkdir(parents=True,exist_ok=True)
    dest=output/'da' if language=='da' else (output/'v2' if overlay else output)
    dest.mkdir(parents=True,exist_ok=True)
    css=(P(__file__).parent/'style.css').read_text().replace('--accent:#2775b8','--accent:'+cfg['color'])
    (dest/'style.css').write_text(css)
    title=esc(cfg['title']); status=esc(cfg['status'])
    da=language=='da'
    labels={
        'Executive summary':'Resumé','Book':'Bog','Presentation':'Præsentation','Provenance':'Dokumentation',
        'Repository':'GitHub-repository','Explore the reading edition':'Læs V2-udgaven','Read or download':'Læs eller hent',
        'Concise overview, evidence boundaries and next steps.':'Kort overblik, evidensgrænser og næste skridt.',
        'Substantive public reading edition in HTML, PDF and EPUB.':'Dansk læseudgave i HTML, PDF og EPUB.',
        'Editable PowerPoint and PDF slide deck.':'Redigerbar PowerPoint og PDF.',
        'Open the book':'Åbn bogen','View slides':'Se slides','What matters':'Det centrale',
        'One programme, three distinct responsibilities':'Ét program, tre forskellige ansvar','Explore':'Læs mere',
        'Sources and status':'Kilder og status','Previous Foundation publications and resources':'Tidligere Foundation-publikationer',
        'Canonical AI behavioural preamble':'Kanonisk AI-adfærdspræambel','Human opportunity · V2 RC1':'Menneskelige muligheder · V2 RC1',
        'Read the full chapter':'Læs hele afsnittet','Markdown source':'Markdown-kilde','PDF slides':'PDF-slides',
        'Accessible slide outline':'Tilgængelig oversigt over slides','Publications':'Publikationer',
        'Editorial reading edition, not a validated release or a new canonical baseline. Private review records are not part of this publication.':'Redaktionel læseudgave, ikke en valideret udgivelse eller et nyt kanonisk fundament. Private reviewerbesvarelser er ikke offentliggjort.'
    }
    def tr(s):return labels.get(s,s) if da else s
    base_url='https://froekjaer.github.io/'+cfg['repository'].split('/')[-1]+'/'
    has_da=(project/'publication/rc1/da/publication.json').is_file()
    langlink=('<a href="'+base_url+'">English</a>' if da else ('<a href="'+base_url+'da/" lang="da">Dansk</a>' if has_da else ''))
    def page(name,body,prefix=''):
        return f'<!doctype html><html lang="{language}"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(tr(name))} | {title}</title><link rel="stylesheet" href="{prefix}style.css"><header><strong><a href="{prefix}index.html">{title}</a></strong><nav aria-label="{tr("Publications")}"><a href="{prefix}brief/">{tr("Executive summary")}</a> · <a href="{prefix}book/">{tr("Book")}</a> · <a href="{prefix}presentation/">{tr("Presentation")}</a>{(" · "+langlink) if langlink else ""}</nav></header><main>{body}</main><footer>{title} · {status} · <a href="{prefix}manifests/publication-manifest.json">{tr("Provenance")}</a> · <a href="https://github.com/{esc(cfg["repository"])}">{tr("Repository")}</a></footer></html>'
    def card(t,b,link,label):return f'<section class="card"><h3>{esc(tr(t))}</h3><p>{esc(tr(b))}</p><a class="button" href="{link}">{esc(tr(label))}</a></section>'
    def landing(prefix='',legacy=''):
        hero=f'<section class="hero"><div class="eyebrow">{esc(cfg["role"])}</div><h1>{title}</h1><div class="status">{status}</div><p>{esc(cfg["tagline"])}</p><p>{esc(cfg["lead"])}</p><small>{esc(cfg["foundation"])} · {esc(cfg["edition"])}</small></section>'
        if langlink: hero=hero.replace('</section>','<p class="language-switch">'+langlink+'</p></section>')
        pubs='<h2>'+tr('Explore the reading edition')+'</h2><div class="grid">'+card('Executive summary','Concise overview, evidence boundaries and next steps.',prefix+'brief/','Read or download')+card('Book','Substantive public reading edition in HTML, PDF and EPUB.',prefix+'book/','Open the book')+card('Presentation','Editable PowerPoint and PDF slide deck.',prefix+'presentation/','View slides')+'</div>'
        points='<h2>'+tr('What matters')+'</h2><div class="grid">'+''.join(f'<section class="card"><h3>{esc(a)}</h3><p>{esc(b)}</p></section>' for a,b in cfg['points'])+'</div>'
        peers='<h2>'+tr('One programme, three distinct responsibilities')+'</h2><div class="grid">'+''.join(card(a,c,b,'Explore') for a,b,c in cfg['peers'])+'</div>'
        refs='<h2>'+tr('Sources and status')+'</h2><ul>'+''.join(f'<li><a href="{esc(b)}">{esc(a)}</a></li>' for a,b in cfg['sources'])+'</ul><p>'+tr('Editorial reading edition, not a validated release or a new canonical baseline. Private review records are not part of this publication.')+'</p>'
        if legacy: refs+=f'<p><a href="{legacy}">{tr("Previous Foundation publications and resources")}</a></p>'
        if cfg['repository'].endswith('/mission-framework'):refs+=f'<p><a href="https://github.com/froekjaer/mission-framework/blob/main/docs/operational/AI-BEHAVIOURAL-PREAMBLE.md">{tr("Canonical AI behavioural preamble")}</a></p>'
        feature=''
        if 'feature' in cfg:
            f=cfg['feature']
            feature='<section class="feature" aria-labelledby="feature-title"><div class="eyebrow">'+tr('Human opportunity · V2 RC1')+'</div><h2 id="feature-title">'+esc(f['title'])+'</h2><p>'+esc(f['lead'])+'</p><div class="grid">'+''.join('<section class="card"><h3>'+esc(a)+'</h3><p>'+esc(b)+'</p></section>' for a,b in f['examples'])+'</div><p><strong>'+esc(f['commitment'])+'</strong></p><p class="quiet">'+esc(f['evidence'])+'</p><a class="button" href="'+prefix+'book/#'+esc(f['anchor'])+'">'+tr('Read the full chapter')+'</a></section>'
        pilot=''
        if pilot_url:
            pilot='<section class="feature" aria-labelledby="pilot-title"><div class="eyebrow">Dansk forskningsoplæg · DK-PILOT-01</div><h2 id="pilot-title">Fra idé til dansk pilotprojekt</h2><p>Et selvstændigt forslag til samdesign, syntetisk afprøvning og senere uafhængig sammenligning af AI-støttet deltagelse med eksisterende dansk støtte. Ingen deltagere eller intervention er godkendt.</p><a class="button" href="'+esc(pilot_url)+'">Læs pilotoplægget</a></section>'
        return hero+feature+pilot+pubs+points+peers+refs
    (dest/'index.html').write_text(page(cfg['title'],landing(legacy='../legacy-index.html' if overlay or da else ('legacy-index.html' if (project/'index.html').exists() else ''))))
    documents=[('book','book'),('brief','executive-summary')] + ([('pilot','pilot')] if has_pilot else [])
    for sub,stem in documents:
        folder=dest/sub;folder.mkdir(exist_ok=True)
        md=src/(stem+'.md');shutil.copyfile(md,folder/md.name)
        body=subprocess.check_output(['pandoc','-f','gfm-raw_html','-t','html5',str(md)],text=True)
        links=f'<div class="links"><a href="{stem}.pdf">PDF</a><a href="{stem}.md">{tr("Markdown source")}</a>'+('<a href="book.epub">EPUB</a>' if sub=='book' else '')+'</div>'
        (folder/'index.html').write_text(page('Book' if sub=='book' else ('Dansk pilotoplæg' if sub=='pilot' else 'Executive summary'),links+'<article>'+body+'</article>','../'))
        if shutil.which('weasyprint'):
            run('weasyprint',str(folder/'index.html'),str(folder/(stem+'.pdf')))
        else:
            with tempfile.TemporaryDirectory() as tmp:
                tmp=P(tmp); doc=tmp/(stem+'.docx')
                run('pandoc','-f','gfm-raw_html',str(md),'-o',str(doc))
                run('soffice','-env:UserInstallation='+ (tmp/'profile').as_uri(),'--headless','--convert-to','pdf','--outdir',str(tmp),str(doc))
                shutil.copyfile(tmp/(stem+'.pdf'),folder/(stem+'.pdf'))
        if sub=='book':run('pandoc','-f','gfm-raw_html',str(md),'--metadata','title='+cfg['title']+' — V2 RC1','--metadata','lang='+language,'-o',str(folder/'book.epub'))
    d=dest/'presentation';d.mkdir(exist_ok=True)
    for f in ['presentation.pptx','presentation.pdf']:shutil.copyfile(src/f,d/f)
    deck=json.loads((src/'slides.json').read_text()); outline=''.join('<section class="card"><h3>'+esc(t)+'</h3><p>'+esc(s)+'</p><ul>'+''.join('<li><strong>'+esc(a)+'</strong> — '+esc(b)+'</li>' for a,b in rows)+'</ul></section>' for t,s,rows in deck['deck'])
    (d/'index.html').write_text(page('Presentation','<h1>'+tr('Presentation')+'</h1><p>'+status+'</p><div class="links"><a class="button" href="presentation.pptx">PowerPoint</a><a href="presentation.pdf">'+tr('PDF slides')+'</a></div><h2>'+tr('Accessible slide outline')+'</h2>'+outline,'../'))
    manifest=dest/'manifests';manifest.mkdir(exist_ok=True)
    (dest/'publication-catalog.json').write_text(json.dumps({'edition':cfg['edition'],'status':cfg['status'],'publications':['brief/','book/','presentation/']+(['pilot/'] if has_pilot else [])},indent=2)+'\n')
    assets={str(p.relative_to(dest)):sha(p) for p in sorted(dest.rglob('*')) if p.is_file() and p.name not in ['publication-manifest.json','SHA256SUMS','legacy-index.html']}
    (manifest/'publication-manifest.json').write_text(json.dumps({'language':language,'repository':cfg['repository'],'source_commit':commit,'foundation_commit':cfg['source_commit'],'pipeline_commit':pipeline_commit,'status':cfg['status'],'inputs':{n:sha(src/n) for n in ['publication.json',*allow]},'outputs':assets,'pdf_renderer':'weasyprint' if shutil.which('weasyprint') else 'pandoc/LibreOffice','deck':'checked-in native slide artifact, copied unchanged','limits':'Editorial RC1; not validated or canonical.'},indent=2)+'\n')
    (dest/'SHA256SUMS').write_text(''.join(f'{sha(dest/n)}  {n}\n' for n in [*assets,'manifests/publication-manifest.json']))
    if overlay and not da:
        if (output/'index.html').exists():shutil.copyfile(output/'index.html',output/'legacy-index.html')
        old_manifest=output/'manifests/publication-manifest.json'
        if old_manifest.exists():
            old=json.loads(old_manifest.read_text())
            for entry in old.get('artefacts',[]):
                if entry['path']=='index.html': entry['path']='legacy-index.html'
            old_manifest.write_text(json.dumps(old,indent=2)+'\n')
            (output/'manifests/SHA256SUMS').write_text(''.join(x['sha256']+'  '+x['path']+'\n' for x in old.get('artefacts',[])))
        (output/'index.html').write_text(page(cfg['title'],landing('v2/','legacy-index.html'),'v2/'))
    elif not da and (project/'index.html').exists() and not (output/'legacy-index.html').exists():shutil.copyfile(project/'index.html',output/'legacy-index.html')
    (output/'.nojekyll').touch()
    if language=='en' and has_da:
        build(project,output,commit,pipeline_commit,False,'da')
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--project',type=P,required=True);a.add_argument('--output',type=P,required=True);a.add_argument('--source-commit',required=True);a.add_argument('--pipeline-commit',required=True);a.add_argument('--overlay',action='store_true');v=a.parse_args()
    build(v.project,v.output,v.source_commit,v.pipeline_commit,v.overlay)
