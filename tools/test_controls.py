"""Skipping scenes, moving the controls around, and the eyes in the sky.   python tools/test_controls.py controls|eyes"""
from pw import *
bad = 0
def ok(n, c, x=''):
    global bad; bad += not c; print('ok  ' if c else 'FAIL', n, x)
PAD = "()=>{window.B=Array(17).fill(0);window.AX=[0,0,0,0];navigator.getGamepads=()=>[{connected:true,mapping:'standard',id:'Xbox',axes:AX,buttons:B.map(v=>({pressed:!!v,value:v}))}]}"
with Page(1280, 720) as p:
    g = p.evaluate; w = p.wait_for_timeout; p.wait_for_function('window.ready'); w(300)
    def tap(i, ms=70): g('i=>{B[i]=1}', i); w(ms); g('i=>{B[i]=0}', i); w(90)
    if sys.argv[1] == 'controls':
        g(PAD); cell = lambda name, k: p.locator(f'#panel tr:has(td:first-child:text-matches("^{name}"))').first.locator('button').nth(k)
        p.click('#menu button:has-text("Controls")'); ok('every action is listed', p.locator('#panel tr').count() == 15); p.screenshot(path=str(ROOT / 'shots/c_controls.png'))
        cell('Roll', 0).click(); p.keyboard.press('KeyV'); ok('roll moves to V', cell('Roll', 0).inner_text() == 'V'); w(400); cell('Parry', 0).click(); p.keyboard.press('KeyV'); ok('a taken key is swapped', (cell('Parry', 0).inner_text(), cell('Roll', 0).inner_text()) == ('V', 'Q'))
        w(400); cell('Drink', 0).click(); p.keyboard.press('ControlLeft'); s = cell('Drink', 0).inner_text(); p.keyboard.press('Escape'); ok('Ctrl is refused, Escape cancels', s == 'Not that one' and cell('Drink', 0).inner_text() == 'E' and p.is_visible('#panel')); w(400)
        cell('Drink', 0).click(); box = cell('Drink', 0).bounding_box(); p.mouse.click(box['x'] + 5, box['y'] + 5, button='middle'); ok('mouse buttons work too', cell('Drink', 0).inner_text() == 'Middle click'); w(400)
        cell('Light attack', 1).click(); tap(2); ok('a controller button moves, and swaps', (cell('Light attack', 1).inner_text(), cell('Drink for mana', 1).inner_text(), cell('Drink for health', 1).inner_text()) == ('X', 'RB', 'Y')); w(400); tap(13); ok('the D-pad walks through the list', g('document.activeElement.innerText') == 'RT', g('document.activeElement.innerText')); tap(1); ok('B goes back', p.is_visible('#menu'))
        p.reload(); p.wait_for_function('window.ready'); w(300); g(PAD); p.click('#menu button:has-text("Controls")'); ok('still there after closing the game', (cell('Roll', 0).inner_text(), cell('Light attack', 1).inner_text()) == ('Q', 'X')); tap(1)
        g('G.begin(0)'); p.wait_for_function('!G.fight.changing&&G.state==="play"', timeout=20000); g('()=>{const f=G.fight;f.boss.opener=null;f.boss.wait=99;f.you.max=f.you.hp=1e6}'); kind = lambda: g('G.fight.you.kind+(G.fight.you.move?" "+G.fight.you.move.id:"")')
        g('()=>{G.fight.boss.wait=99;G.fight.you.pos.set(0,0,18)}'); w(500); g('B[2]=1'); w(60); s = kind(); x = g('[G.state,G.input?.pad,G.fight.changing?.t,G.fight.you.buf]'); g('B[2]=0'); print(x); ok('X attacks now', s == 'move light1', s); w(1100); g("G.fight.boss.wait=99"); p.keyboard.down('KeyQ'); w(60); s = kind(); p.keyboard.up('KeyQ'); ok('Q rolls now', s in ('roll', 'step'), s); w(900)
        g('B[1]=1'); g('AX[1]=-1'); w(500); s = g('G.fight.you.running'); ok('holding B still runs', s > .1, s)
        # he falls while B is held down and then hammered: the scene has to survive it
        g('()=>{G.fight.boss.free();G.fight.you.safe=99;G.fight.hurtBoss(99999,0,G.fight.boss.rig.j.chest,"light")}'); w(1800); a = g('G.fight.changing?.cut'); g('B[1]=0'); g('AX[1]=0')
        for _ in range(16): tap(1, 60)
        c = g('[!!G.fight.changing, !!G.fight.changing?.cut, G.fight.changing?.t]'); ok('holding from before and hammering roll skip nothing', not a and c[0] and not c[1], c); p.screenshot(path=str(ROOT / 'shots/c_skip0.png')); g('B[1]=1'); w(600); ok('half a hold is not enough', not g('!!G.fight.changing?.cut')); p.screenshot(path=str(ROOT / 'shots/c_skip.png')); w(700); ok('a full hold skips', g('!!G.fight.changing?.cut||!G.fight.changing')); g('B[1]=0'); w(1500); ok('and phase two starts', g('G.fight.phase') == 1)
        # controls saved before there were two kinds of pots
        g("()=>{localStorage.pupil=JSON.stringify({v:2,cap:60,pad:{light:5,heavy:7,roll:1,run:1,jump:0,skill:6,parry:4,heal:2,lock:11},keys:{light:'m0',heavy:'m2',roll:'Space',run:'ShiftLeft',jump:'KeyX',skill:'KeyR',parry:'KeyQ',heal:'KeyE',lock:'Tab',up:'KeyW',down:'KeyS',left:'KeyA',right:'KeyD'}})}"); p.reload(); p.wait_for_function('window.ready'); s = g('(()=>{const s=JSON.parse(localStorage.pupil);return [s.pad.heal,s.pad.mana,s.keys.mana,s.keys.jump].join()})()'); ok('old saved controls get the new pot', s == '3,2,KeyC,KeyX', s)
        g("()=>{localStorage.removeItem('pupil')}")
    else:
        SEEN = "k=>{const s=G.watchers.slots.find(s=>s.k===k);if(!s?.on)return null;const v=G.cam.position.clone().set(s.x,s.y,s.z).project(G.cam);return [+v.x.toFixed(2),+v.y.toFixed(2),+s.open.toFixed(2),v.z<1]}"; ALL = ['left', 'right', 'greed', 'parry', 'heal', 'back']
        g("()=>{G.manual=false;G.begin(0)}"); w(700); g("()=>{G.manual=true;G.S={x:0,y:0,lookX:0,lookY:0,press:null};G.run=n=>{for(let i=0;i<n;i++){const f=G.fight;f.boss.wait=99;f.boss.opener=null;G.frame(1/60,G.S)}};G.run(100)}")
        g("()=>{const L=G.fight.learn;L.n.left=L.of.left=9;G.run(50)}"); s = g(SEEN, 'left'); ok('he is sure of something: an eye opens on the screen', s and abs(s[0]) < .85 and abs(s[1]) < .9 and s[2] > .8, s); p.screenshot(path=str(ROOT / 'shots/e_0.png'))
        g("()=>{const L=G.fight.learn;L.n.left=0;L.of.left=9;G.run(200)}"); ok('you change your ways, it stays open', g(SEEN, 'left') is not None and not g('G.fight.learn.open.left')); n = []
        for k in (.85, .70, .55, .42, .28, .12): g("k=>{const b=G.fight.boss;b.hp=b.max*k;G.run(130)}", k); n.append(g('G.watchers.count'))
        ok('all six are open before he runs out', n[-1] == 6 and n[0] < 4, n); p.screenshot(path=str(ROOT / 'shots/e_many.png'))
        out = g("k=>{const f=" + SEEN + ";G.setLock(false);let o=0,n=0,why=[];for(let i=0;i<360;i++){G.fight.boss.wait=99;G.frame(1/60,{...G.S,lookX:.0175*1.5});for(const q of k){const s=f(q);n++;if(!s||!s[3]||Math.abs(s[0])>1||Math.abs(s[1])>1){o++;if(why.length<4)why.push([i,q,s])}}}G.setLock(true);return [o,n,why]}", ALL); ok('open eyes stay on the screen while you spin around', out[0] == 0, out); p.screenshot(path=str(ROOT / 'shots/e_spin.png'))
        g("()=>{G.fight.you.safe=99;G.fight.hurtBoss(99999,0,G.fight.boss.rig.j.chest,'light');let n=0;while(n++<1500&&G.fight.changing&&G.fight.changing.t<7.45)G.frame(1/60,G.S)}"); ok('he cuts all six', g('G.watchers.slots.every(s=>s.cut>0)')); g("()=>{let n=0;while(n++<1500&&G.fight.changing)G.frame(1/60,G.S)}"); ok('and they are gone in phase two', g('G.fight.phase') == 1 and g('G.watchers.u.uGone.value') == 1)
        for ph in (1, 2): g('n=>{G.manual=false;G.begin(n)}', ph); w(800); g("()=>{G.manual=true;G.run(60);const L=G.fight.learn;L.n.heal=L.of.heal=9;G.run(30)}"); ok(f'phase {ph + 1}: he still learns, without a new eye', g('G.fight.learn.known.heal') and g('G.watchers.count') == 0 and 'You drink' in p.inner_text('#toast'), p.inner_text('#toast'))
    print(p.errors[:3]); bad += len(p.errors)
print(bad, 'failed')
