"""v4.2 : colonne des joueurs (gris puis allumés) ; « Lequel de ces nombres » n’est plus proposé en saisie libre"""
import asyncio,os,json
from playwright.async_api import async_playwright
B='http://127.0.0.1:8770/';OUT='/tmp/claude-0/e5_'
MOCK=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'mock_rt.js')).read()
errs=[];bad=[]
def check(c,msg):
    print(('OK  ' if c else 'KO  ')+msg)
    if not c: bad.append(msg)
async def main():
    async with async_playwright() as pw:
        br=await pw.chromium.launch();ctx=await br.new_context();await ctx.add_init_script(MOCK)
        prof=await ctx.new_page();prof.on('pageerror',lambda e:errs.append(str(e)));prof.on('console',lambda m:errs.append(m.text) if m.type=='error' else None)
        await prof.set_viewport_size({'width':1366,'height':800});await prof.goto(B+'prof.html');await prof.wait_for_timeout(600)
        await prof.evaluate('P.read=0;P.sel=["diviseurs"];P.nq=6;P.fk=["libre","qcm"];P.fmt="mix";P.mode="duel";P.nt=2;P.auto=false;P.bet=false;P.dur=30;saveSetup();refreshAll()')
        await prof.click('#b-gen');await prof.wait_for_timeout(400)
        L=await prof.evaluate('QS.filter(function(q){return q.libre&&/Lequel de ces/.test(q.q)}).length')
        check(L==0,'« Lequel de ces nombres… » jamais en saisie libre (%d)'%L)
        await prof.click('#b-open');await prof.wait_for_timeout(900)
        code=(await prof.text_content('#lb-code')).strip();S={}
        for name,team in [('Zoé',0),('Adam',0),('Noa',1),('Léa',1)]:
            s=await ctx.new_page();await s.set_viewport_size({'width':390,'height':844})
            await s.add_init_script('try{localStorage.removeItem("fm3_sess");localStorage.removeItem("fm3_pseudo")}catch(e){}')
            await s.goto(B+'eleve.html?c='+code);await s.wait_for_timeout(500);await s.fill('#ps-in',name);await s.click('#ps-go');await s.wait_for_timeout(500)
            await s.click('.tcard[data-k="%d"]'%team);await s.wait_for_timeout(300);S[name]=s
        await prof.wait_for_timeout(500);await prof.click('#lb-start');await prof.wait_for_timeout(500);await prof.click('#ru-go');await prof.wait_for_timeout(3900)
        names=await prof.evaluate('Array.from(document.querySelectorAll("#gl-list li")).map(function(l){return l.textContent+":"+l.className})')
        print(names)
        check(len(names)==4 and all(n.endswith(':wait') for n in names),'4 joueurs listés en gris avant toute réponse')
        check(names==sorted(names,key=lambda x:x.lower()) or [n.split(':')[0] for n in names]==['Adam','Léa','Noa','Zoé'],'ordre alphabétique stable')
        await prof.screenshot(path=OUT+'v42_wait.png')
        # une réponse
        q=json.loads(await prof.evaluate('JSON.stringify({libre:!!G.qs[G.i].libre,ans:G.qs[G.i].ans})'))
        if q['libre']:
            await S['Noa'].fill('#q-in','1') if await S['Noa'].locator('#q-in').count() else None
        else: await S['Noa'].click('#q-ans .ab[data-k="0"]')
        await prof.wait_for_timeout(900)
        st=await prof.evaluate('Array.from(document.querySelectorAll("#gl-list li")).map(function(l){return l.textContent+":"+l.className})')
        print(st)
        if not q['libre']:
            check(any(x.startswith('Noa') and x.endswith(':on') for x in st) and sum(x.endswith(':wait') for x in st)==3,'Noa s’allume, les 3 autres restent grises')
        await prof.screenshot(path=OUT+'v42_on.png')
        await br.close()
    print('erreurs JS :',errs or 'aucune');print('ÉCHECS :',bad or 'aucun')
asyncio.run(main())
