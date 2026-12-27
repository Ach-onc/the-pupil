"""Dev mode: every button in it, and the empty ground.   python tools/test_dev.py panel|ground 0..3"""
from pw import *
bad = 0
def ok(n, c, x=''):
    global bad; bad += not c; print('ok  ' if c else 'FAIL', n, x)
with Page(1280, 720) as p:
    g = p.evaluate; w = p.wait_for_timeout; p.wait_for_function('window.ready', timeout=20000); w(300)
    do = lambda k: p.click(f"#panel [data-do='{k}']"); dev = lambda: p.click('#menu button:has-text("Dev mode")'); shot = lambda n: p.screenshot(path=str(ROOT / f'shots/{n}.png'))
    if sys.argv[1] == 'panel':
        p.click('#menu button:has-text("Settings")'); ok('no shake or impact sliders in the settings', p.locator('#panel input').count() == 4, p.locator('#panel input').count()); p.click('#panel .back')
        dev(); p.fill('#panel input[name=shake]', '1.5'); p.fill('#panel input[name=ink]', '0.4'); ok('shake and impact in percent', p.locator('#panel output').all_inner_texts() == ['150%', '40%'] and g('G.dev.shake') == 1.5); p.fill('#panel input[name=shake]', '1'); p.fill('#panel input[name=ink]', '1')
        for n, name in ((1, 'one'), (2, 'two'), (3, 'three'), (0, 'title')): do(f'music {n}'); p.wait_for_function('n=>G.sound.playing?.n===n', arg=name, timeout=6000); ok(f'music: {name}', True)
        do('music 4'); w(200); ok('music: dance', g('G.sound.mode') == 4); do('music -1'); w(300); ok('silence', g('!G.sound.playing')); do('immune'); shot('d_panel'); ok("can't die is on", g('G.dev.immune'))
        do('phase 1'); w(900); ok('starts in the second phase', g('[G.state,G.fight.phase].join()') == 'play,1'); g('()=>{for(let i=0;i<5;i++){G.fight.you.safe=0;G.fight.you.kind="free";G.fight.hurtYou(60,{id:"test"})}}'); w(300); ok('hits land but take nothing', g('G.fight.you.hp') == 100 and g('G.fight.stats.hitsTaken') == 5 and g('G.state') == 'play')
        p.keyboard.press('Escape'); w(400); dev(); ok('also there while paused', p.is_visible('#panel')); do('immune')
        for n in (0, 1, 2):
            do(f'scene {n}'); w(1500); ok(f'cutscene {n} plays', g('G.fight.changing?.to') == n and g('G.state') == 'play'); g('()=>{G.fight.changing.t=G.fight.changing.len-1.4}'); p.wait_for_selector('#panel [data-do]', timeout=9000); ok('and comes back here', g('G.state') == 'title')
        t = g('localStorage.pupil'); do('scene 3'); p.wait_for_selector('#menu button:has-text("Again")', timeout=9000); ok('you die', True); p.click('#menu button:has-text("Leave")'); w(900); dev(); do('scene 4'); p.wait_for_selector('#end .emote', timeout=9000); import json; ok('you win, and it is not counted', json.loads(t)['wins'] == json.loads(g('localStorage.pupil'))['wins'])
    else:
        dev(); do('ground'); w(900); ok('nobody there', g('G.state') == 'play' and not g('G.boss().group.visible') and p.is_visible('#show') and not g('G.watchers.mesh.visible')); who = int(sys.argv[2])
        g("()=>{G.manual=true;G.S={x:0,y:0,lookX:0,lookY:0,press:null};G.run=n=>{for(let i=0;i<n;i++)G.frame(1/60,G.S)}}"); g('G.frame(1/60,{...G.S,press:"light"})'); g('G.run(4)'); ok('you can swing there yourself', g('G.fight.you.move?.id') == 'light1')
        for i in range(who): g('G.manual=false'); p.keyboard.press('KeyC'); w(900); g('G.manual=true')
        n = g('G.ground.list.length'); still = []
        for i in range(n):
            name = g('G.ground.now.name'); m = g("()=>{let moved=0,bad=0;const a=G.ground.actor,j=a.rig.j,q=j.haR.clone();for(let i=0;i<80;i++){G.frame(1/30,G.S);moved=Math.max(moved,j.haR.distanceTo(q));if(!Number.isFinite(j.haR.x+j.tip.y))bad++}return [moved,bad]}")
            if m[1] or m[0] < .12 and name not in ('Standing', 'You control it'): still.append((name, m))
            if (who, i) in ((0, 9), (0, 21), (2, 1), (3, 6)): g("n=>{G.ground.pick(0);for(let i=0;i<n;i++)G.frame(1/60,G.S)}", 52 if who < 2 else 75); shot(f'd_g{who}_{i}')
            p.keyboard.press('ArrowRight'); print(i, name, end=' | ', flush=True)
        ok(f"\nevery animation of {['yours', 'his, 1', 'his, 2', 'his, 3'][who]} plays", not still, f'{n} {still}')
        for _ in range(4): p.keyboard.press('ArrowDown')
        a = g('G.fight.time'); g('G.run(30)'); ok('frozen', 'frozen' in p.inner_text('#show') and g('G.fight.time') == a); p.keyboard.press('Escape'); w(200); g('G.manual=false'); w(300); ok('leave', p.is_visible('#menu button:has-text("Leave")')); p.click('#menu button:has-text("Leave")'); w(900); p.click('#menu button:has-text("Fight")'); w(600); ok('and a normal fight is back', g('!G.fight.ground') and g('G.watchers.mesh.visible') and not p.is_visible('#show'))
    print(p.errors[:3]); bad += len(p.errors)
print(bad, 'failed')
