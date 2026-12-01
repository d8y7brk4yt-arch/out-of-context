import unittest,time
import server as g

class GameTests(unittest.TestCase):
    def setUp(self): g.ROOMS.clear()
    def room(self,n,speed='normal'):
        h=g.dispatch('/api/create',{'name':'Host','adult':True,'rounds':7,'speed':speed}); self.code=h['state']['code']; self.tokens=[h['token']]
        for i in range(1,n): self.tokens.append(g.dispatch('/api/join',{'code':self.code,'name':f'P{i}','adult':True})['token'])
        self.r=g.ROOMS[self.code]
    def act(self,i,action,**kw): return g.dispatch('/api/'+action,{'token':self.tokens[i],'code':self.code,'round':self.r['round'],'phase':self.r['phase'],**kw})
    def test_complete_games(self):
        for n in (3,10):
            self.room(n); self.act(0,'start'); questions=set()
            for k in range(7):
                for i in range(n):
                    st=self.act(i,'state'); self.assertNotIn('comment',st); questions.add(st['question']); self.act(i,'answer',text=f'R{k} A{i}')
                for i in range(n):
                    st=self.act(i,'state'); self.assertNotEqual(st['comment'],f'R{k} A{i}'); self.assertNotIn('question',st); self.act(i,'post',text=f'P{i}',profile='Account')
                for i in range(n):
                    feed=self.act(i,'state')['feed']; self.assertTrue(all('author' not in x and 'votes' not in x and 'question' not in x for x in feed)); own=next(x['id'] for x in feed if x['own']); self.assertRaises(ValueError,self.act,i,'vote',id=own); self.act(i,'vote',id=next(x['id'] for x in feed if not x['own']))
                self.assertEqual(sum(p['score'] for p in self.r['players'].values()),n*(k+1))
                if k<6:
                    for i in range(n):self.act(i,'ready')
            self.assertEqual(len(questions),7*n); self.assertEqual(self.r['phase'],'end'); self.act(0,'rematch'); self.assertEqual(self.r['round'],1)
    def test_timeout_and_pause(self):
        self.room(3,'fast'); self.act(0,'start');self.assertEqual(g.duration(self.r,'answer'),26); self.act(0,'pause');self.assertIsNone(self.r['deadline']); self.act(0,'pause');self.assertIsNotNone(self.r['deadline'])
        for _ in range(3):self.act(0,'extend')
        self.assertRaises(ValueError,self.act,0,'extend');self.act(0,'draft',text='Automatisch');self.r['deadline']=time.time()-1; self.act(0,'state'); self.assertEqual(self.r['answers'][self.tokens[0]],'Automatisch');self.assertEqual(len(self.r['fallback']),2)
        self.act(0,'draft',text='AutoPost',profile='');self.act(1,'post',text='Post',profile='Autor'); self.r['deadline']=time.time()-1;self.act(0,'state'); self.assertEqual(self.r['posts'][self.tokens[0]]['profile'],'Anonymer Account');self.assertEqual(len(self.r['order']),2);self.act(0,'vote',id='skip');self.act(1,'vote',id='skip');self.act(2,'vote',id='skip');self.assertEqual(self.r['hall'],[])
    def test_host_transfer_and_kick(self):
        self.room(3); self.r['players'][self.tokens[0]]['seen']=time.time()-31;self.act(1,'state'); self.assertEqual(self.r['host'],self.tokens[1]); self.act(1,'kick',id=self.r['players'][self.tokens[0]]['public']);self.assertEqual(len(self.r['players']),2)
    def test_room_capacity(self):
        h=g.dispatch('/api/create',{'name':'Host','adult':True,'capacity':3}); code=h['state']['code']; self.assertEqual(h['state']['capacity'],3)
        for i in range(2): g.dispatch('/api/join',{'code':code,'name':f'P{i}','adult':True})
        self.assertRaises(ValueError,g.dispatch,'/api/join',{'code':code,'name':'Overflow','adult':True})
        self.assertRaises(ValueError,g.dispatch,'/api/create',{'name':'Host','adult':True,'capacity':11})
    def test_stale_action(self):
        self.room(3);self.act(0,'start');self.assertRaises(ValueError,self.act,0,'draft',round=0,text='stale')

if __name__=='__main__':unittest.main(verbosity=2)
