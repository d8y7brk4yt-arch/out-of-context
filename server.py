import json, random, secrets, threading, time, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from questions import QUESTIONS
ROOT=Path(__file__).parent
LOCK=threading.RLock(); ROOMS={}
FORMATS=['FEED','KLEINANZEIGEN','DATING','LINKEDIN','BREAKING NEWS','REZENSION','DISCORD']
DURATIONS={'answer':35,'post':65,'vote':65,'result':35}
SPEEDS={'fast':0.75,'normal':1,'relaxed':1.5}

def duration(r,p): return round(DURATIONS[p]*SPEEDS[r.get('speed','normal')])
def present(x): return time.time()-x.get('seen',0)<15

def check(ok,msg):
    if not ok: raise ValueError(msg)
def phase(r,p):
    r['phase']=p; r['paused']=None; r['extensions']=0; r['deadline']=time.time()+duration(r,p) if p in DURATIONS else None

def start_round(r):
    ids=list(r['players']); shuffled=ids[:]; random.shuffle(shuffled)
    r['assigned']={p:shuffled[(i+1)%len(ids)] for i,p in enumerate(shuffled)}
    r['drafts']={}; r['fallback']=set(); r['ready']=set(); r['questions']=dict(zip(ids,[r['deck'].pop() for _ in ids])); r['answers']={}; r['posts']={}; r['votes']={}; r['order']=[]; r['round']+=1
    r['format']='FEED' if r['round']==1 else 'NO LIMITS' if r['round']==r['rounds'] else r['formats'][(r['round']-2)%len(r['formats'])]; phase(r,'answer')
def finish(r):
    for i,a in r['order']: r['players'][a]['score']+=sum(v==i for v in r['votes'].values())
    phase(r,'end' if r['round']==r['rounds'] else 'result')
    r['hall']+=sorted([{'profile':r['posts'][a]['profile'],'post':r['posts'][a]['text'],'comment':r['answers'][r['assigned'][a]],'author':r['players'][a]['name'],'votes':sum(v==i for v in r['votes'].values()),'format':r['format']} for i,a in r['order'] if sum(v==i for v in r['votes'].values())>0],key=lambda x:-x['votes'])[:1]
def advance(r):
    p=r['phase']; n=len(r['players']);
    if r.get('paused') is not None: return
    expired=r['deadline'] is not None and time.time()>=r['deadline']
    if p=='answer' and (expired or len(r['answers'])==n):
        for i in r['players']:
            if i not in r['answers']:
                text=r['drafts'].get(i,{}).get('text','').strip()
                if text: r['answers'][i]=text
                else:
                    r['fallback'].add(i); r['answers'][i]=random.choice(['Das war definitiv nicht mein Plan.','Nur wenn niemand davon erfährt.','Ich habe das unterschätzt.','Nie wieder.'])
        r['drafts']={}
        phase(r,'post')
    elif p=='post' and (expired or len(r['posts'])==n):
        for i in r['players']:
            draft=r['drafts'].get(i,{})
            if i not in r['posts'] and draft.get('text','').strip(): r['posts'][i]={'text':draft['text'].strip(),'profile':draft.get('profile','').strip() or 'Anonymer Account'}
        r['drafts']={}; order=list(r['posts']); random.shuffle(order); r['order']=[(secrets.token_hex(8),a) for a in order]
        if len(order)<2: finish(r)
        else: phase(r,'vote')
    elif p=='vote' and (expired or len(r['votes'])==n): finish(r)
    elif p=='result' and (expired or len(r['ready'])==n): start_round(r)
def state(r,p):
    advance(r); ph=r['phase']; players=r['players']; me=players[p]; host=p==r['host']; out={'code':r['code'],'phase':ph,'deadline':r['deadline'],'serverTime':time.time(),'round':r['round'],'rounds':r['rounds'],'capacity':r.get('capacity',10),'me':me['public'],'name':me['name'],'host':host,'paused':r.get('paused'),'duration':duration(r,ph) if ph in DURATIONS else None,'extensions':r.get('extensions',0),'speed':r.get('speed','normal'),'ready':p in r.get('ready',set()),'players':[{'id':x['public'],'name':x['name'],'score':x['score'],'host':i==r['host'],'online':present(x),'ready':i in r.get('ready',set()),'done':i in r.get({'answer':'answers','post':'posts','vote':'votes'}.get(ph,''),{})} for i,x in players.items()]}
    if ph=='answer': out.update(question=r['questions'][p],submitted=p in r['answers'])
    if ph=='post': out.update(comment=r['answers'][r['assigned'][p]],fallback=r['assigned'][p] in r['fallback'],format=r['format'],submitted=p in r['posts'])
    if ph in ('vote','result','end'):
        out['format']=r['format']; out['feed']=[{'id':i,'post':r['posts'][a]['text'],'profile':r['posts'][a]['profile'],'format':r['format'],'comment':r['answers'][r['assigned'][a]],'own':a==p} for i,a in r['order']]
        if ph=='vote': out['submitted']=p in r['votes']; out['myVote']=r['votes'].get(p)
        else:
            for x,(_,a) in zip(out['feed'],r['order']): x.update(author=players[a]['name'],commenter=players[r['assigned'][a]]['name'],question='Ersatzkommentar (keine Antwort abgegeben)' if r['assigned'][a] in r['fallback'] else r['questions'][r['assigned'][a]],votes=sum(v==x['id'] for v in r['votes'].values()))
            out['feed'].sort(key=lambda x:-x['votes']); out['hall']=sorted(r['hall'],key=lambda x:-x['votes'])[:5]
    return out

def person(name): return {'name':name,'score':0,'public':secrets.token_hex(6),'seen':time.time()}
def dispatch(path,d):
    if path in ('/api/create','/api/join'):
        name=str(d.get('name','')).strip(); check(0<len(name)<=24,'Name: 1–24 Zeichen.'); check(d.get('adult') is True,'Bestätige, dass du mindestens 18 bist.')
    if path=='/api/create':
        speed=d.get('speed','normal'); check(isinstance(speed,str) and speed in SPEEDS,'Ungültiges Tempo.'); rounds=int(d.get('rounds',5)); check(3<=rounds<=7,'3–7 Runden auswählen.'); check(len(ROOMS)<500,'Server ausgelastet.'); capacity=int(d.get('capacity',10)); check(3<=capacity<=10,'Spielerlimit: 3–10.')
        code=''.join(secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(5))
        while code in ROOMS: code=''.join(secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(5))
        p=secrets.token_urlsafe(24); deck=QUESTIONS[:]; random.shuffle(deck); formats=FORMATS[1:]; random.shuffle(formats); r={'code':code,'host':p,'players':{p:person(name)},'phase':'lobby','deadline':None,'round':0,'rounds':rounds,'capacity':capacity,'speed':speed,'paused':None,'extensions':0,'deck':deck,'formats':formats,'hall':[],'last':time.time()}; ROOMS[code]=r; return {'token':p,'state':state(r,p)}
    code=str(d.get('code','')).strip().upper(); check(code in ROOMS,'Raum nicht gefunden.'); r=ROOMS[code]
    if path=='/api/join':
        check(r['phase']=='lobby','Diese Partie wurde bereits gestartet.'); check(len(r['players'])<r.get('capacity',10),'Der Raum ist voll.'); check(all(x['name'].casefold()!=name.casefold() for x in r['players'].values()),'Dieser Name ist bereits vergeben.'); p=secrets.token_urlsafe(24); r['players'][p]=person(name); r['last']=time.time(); return {'token':p,'state':state(r,p)}
    p=d.get('token'); check(isinstance(p,str) and p in r['players'],'Sitzung ungültig.'); r['last']=time.time(); r['players'][p]['seen']=time.time();
    if not present(r['players'][r['host']]):
        candidates=[i for i,x in r['players'].items() if present(x)]
        if time.time()-r['players'][r['host']]['seen']>30 and candidates: r['host']=candidates[0]
    advance(r); ph=r['phase']; host=p==r['host']; n=len(r['players'])
    if path=='/api/state': return state(r,p)
    if path=='/api/leave' and ph=='lobby':
        del r['players'][p]
        if not r['players']: del ROOMS[code]
        elif host: r['host']=next(iter(r['players']))
        return {'left':True}
    if path in ('/api/answer','/api/post','/api/vote','/api/draft','/api/ready','/api/next','/api/extend','/api/pause'):
        check(d.get('round')==r['round'] and d.get('phase')==ph,'Die Phase ist bereits weitergelaufen.')
    if path=='/api/kick':
        check(host and ph=='lobby','Nur der Host kann in der Lobby Spieler entfernen.'); target=next((i for i,x in r['players'].items() if x['public']==d.get('id')),None); check(target is not None and target!=p,'Spieler nicht entfernbar.'); del r['players'][target]
    elif path=='/api/draft':
        check(ph in ('answer','post') and p not in r['answers' if ph=='answer' else 'posts'],'Entwurf nicht mehr änderbar.'); text=str(d.get('text','')); profile=str(d.get('profile','')); check(len(text)<= (180 if ph=='answer' else 280) and len(profile)<=45,'Entwurf zu lang.'); r['drafts'][p]={'text':text,'profile':profile}; return {'saved':True}
    elif path=='/api/pause':
        check(host and ph in DURATIONS,'Nur der Host kann pausieren.');
        if r.get('paused') is None: r['paused']=max(1,r['deadline']-time.time()); r['deadline']=None
        else: r['deadline']=time.time()+r['paused']; r['paused']=None
    elif path=='/api/ready':
        check(ph=='result','Keine Auflösung aktiv.'); r['ready'].add(p)
    elif path=='/api/start':
        check(host and ph=='lobby','Nur der Host kann starten.'); check(3<=n<=10,'Mindestens 3 Spieler erforderlich.'); check(all(present(x) for x in r['players'].values()),'Ein Spieler ist offline. Warte auf ihn oder entferne ihn aus der Lobby.'); start_round(r)
    elif path=='/api/answer':
        check(ph=='answer' and p not in r['answers'],'Antwort bereits abgegeben oder Phase beendet.'); val=str(d.get('text','')).strip(); check(0<len(val)<=180,'Antwort: 1–180 Zeichen.'); r['answers'][p]=val
    elif path=='/api/post':
        check(ph=='post' and p not in r['posts'],'Post bereits abgegeben oder Phase beendet.'); val=str(d.get('text','')).strip(); profile=str(d.get('profile','')).strip(); check(0<len(val)<=280 and 0<len(profile)<=45,'Post: 1–280 Zeichen, Profil: 1–45 Zeichen.'); r['posts'][p]={'text':val,'profile':profile}
    elif path=='/api/vote':
        check(ph=='vote' and p not in r['votes'],'Stimme bereits abgegeben oder Phase beendet.'); v=d.get('id'); check(v=='skip' or any(i==v and a!=p for i,a in r['order']),'Der eigene Post ist nicht wählbar.'); r['votes'][p]=v
    elif path=='/api/next':
        check(host and ph=='result','Nur der Host kann die nächste Runde starten.'); start_round(r)
    elif path=='/api/extend':
        check(host and ph in DURATIONS and r['deadline'] is not None,'Nur der Host kann laufende Zeit verlängern.'); check(r['extensions']<3,'Maximal drei Verlängerungen pro Phase.'); r['extensions']+=1; r['deadline']+=15
    elif path=='/api/rematch':
        check(host and ph=='end','Nur der Host kann ein Rematch starten.'); r['deck']=random.sample(QUESTIONS,len(QUESTIONS)); r['round']=0; r['hall']=[]; r['formats']=random.sample(FORMATS[1:],len(FORMATS)-1)
        for x in r['players'].values(): x['score']=0
        start_round(r)
    else: raise ValueError('Unbekannte Aktion.')
    return state(r,p)

class Handler(BaseHTTPRequestHandler):
    def respond(self,status,data,ctype='application/json; charset=utf-8'):
        if not isinstance(data,bytes): data=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(status); self.send_header('Content-Type',ctype); self.send_header('Content-Length',str(len(data))); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Referrer-Policy','no-referrer'); self.send_header('X-Frame-Options','DENY'); self.end_headers(); self.wfile.write(data)
    def do_GET(self):
        if self.path.split('?')[0] in ('/','/index.html'): self.respond(200,(ROOT/'index.html').read_bytes(),'text/html; charset=utf-8')
        elif self.path=='/health': self.respond(200,{'ok':True})
        else: self.respond(404,{'error':'Nicht gefunden.'})
    def do_POST(self):
        try:
            length=int(self.headers.get('Content-Length','0')); check(0<length<=16000,'Ungültige Anfrage.'); d=json.loads(self.rfile.read(length)); check(isinstance(d,dict),'Ungültige Anfrage.')
            with LOCK:
                for key in list(ROOMS):
                    if time.time()-ROOMS[key]['last']>7200: del ROOMS[key]
                result=dispatch(self.path,d)
            self.respond(200,result)
        except (ValueError,TypeError,KeyError) as e: self.respond(400,{'error':str(e)})
    def log_message(self,*args): pass
if __name__=='__main__':
    ThreadingHTTPServer(('0.0.0.0',int(os.environ.get('PORT','8765'))),Handler).serve_forever()
